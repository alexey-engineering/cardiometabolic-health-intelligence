"""Acquire the nine CDC public-use XPT files without replacing originals."""

from __future__ import annotations

import errno
import hashlib
import http.client
import ipaddress
import json
import logging
import os
import socket
import ssl
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import certifi
import numpy as np
import pandas as pd

LOG = logging.getLogger(__name__)
HOST = "wwwn.cdc.gov"
PATH = "/Nchs/Data/Nhanes/Public/2021/DataFiles/"
DATASETS = frozenset(
    {
        "DEMO_L",
        "BMX_L",
        "BPXO_L",
        "GHB_L",
        "GLU_L",
        "TCHOL_L",
        "HDL_L",
        "DIQ_L",
        "FASTQX_L",
    }
)
HEADER = b"HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!"
MAX_BYTES = 8 * 1024 * 1024
CONNECT_TIMEOUT = 12
READ_TIMEOUT = 20
TRANSFER_TIMEOUT = 75
MAX_REDIRECTS = 2
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
ALLOWED_TYPES = {
    "application/octet-stream",
    "application/x-sas-xport",
    "application/x-sas-transport",
    "text/plain",
}


class AcquisitionError(ValueError):
    """An acquisition contract failed and the payload must be discarded."""


def local_path(root: Path, *parts: str) -> Path:
    """Keep fixed pipeline paths within the supplied project."""
    root = root.resolve()
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root) or ".." in path.relative_to(root).parts:
        raise AcquisitionError(f"Path escapes project root: {path}")
    for ancestor in (path, *path.parents):
        if ancestor == root:
            break
        if ancestor.is_symlink():
            raise AcquisitionError(f"Symbolic link in pipeline path: {ancestor}")
    return path


def source_config(root: Path) -> dict:
    with local_path(root, "config", "sources.json").open(encoding="utf-8") as source:
        config = json.load(source)
    datasets = config.get("datasets", {})
    if set(datasets) != DATASETS:
        raise AcquisitionError("Source configuration must enumerate the approved CDC datasets")
    for dataset, spec in datasets.items():
        columns = spec.get("columns")
        expected_rows = spec.get("expected_rows")
        if (
            type(expected_rows) is not int
            or not 1 <= expected_rows <= 100_000
            or not isinstance(columns, list)
            or not columns
            or columns[0] != "SEQN"
            or any(
                not isinstance(column, str)
                or not column.isascii()
                or not column.isalnum()
                or not column.isupper()
                for column in columns
            )
            or len(set(columns)) != len(columns)
        ):
            raise AcquisitionError(f"Invalid source contract for {dataset}")
    return config


def source_url(dataset: str, extension: str = "xpt") -> str:
    if dataset not in DATASETS or extension not in {"xpt", "htm"}:
        raise AcquisitionError("Requested dataset or extension is outside the allowlist")
    return f"https://{HOST}{PATH}{dataset}.{extension}"


def approved_url(url: str, dataset: str) -> str:
    """Return a validated request path, before any DNS lookup or request."""
    expected = source_url(dataset)
    parsed = urlsplit(url)
    reference = urlsplit(expected)
    if (
        parsed.scheme != "https"
        or parsed.netloc != HOST
        or parsed.path.casefold() != reference.path.casefold()
        or parsed.query
        or parsed.fragment
        or unsafe_url_text(url)
    ):
        raise AcquisitionError(f"Download destination rejected for {dataset}")
    return parsed.path


def unsafe_url_text(url: str) -> bool:
    return not url.isascii() or "\\" in url or any(ord(char) <= 32 or ord(char) == 127 for char in url)


def public_addresses(host: str) -> list:
    """Resolve once and reuse only validated addresses in the TLS connection."""
    resolved = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not resolved:
        raise AcquisitionError("CDC host resolved to no usable addresses")
    for family, _, _, _, address in resolved:
        ip = ipaddress.ip_address(address[0])
        if family not in {socket.AF_INET, socket.AF_INET6} or not ip.is_global or ip.is_multicast:
            raise AcquisitionError("CDC host resolved to an address outside the public Internet")
    return resolved


class PublicHTTPSConnection(http.client.HTTPSConnection):
    """Connect to a checked address while authenticating TLS against the CDC host."""

    def connect(self) -> None:
        last_error = None
        deadline = time.monotonic() + CONNECT_TIMEOUT
        for family, kind, protocol, _, address in public_addresses(self.host):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            raw_socket = socket.socket(family, kind, protocol)
            try:
                raw_socket.settimeout(remaining)
                raw_socket.connect(address)
                raw_socket.settimeout(max(0.001, deadline - time.monotonic()))
                self.sock = self._context.wrap_socket(raw_socket, server_hostname=self.host)
                self.sock.settimeout(READ_TIMEOUT)
                return
            except ssl.SSLCertVerificationError:
                raw_socket.close()
                raise
            except OSError as error:
                raw_socket.close()
                last_error = error
        raise TimeoutError("Could not establish HTTPS connection to the CDC") from last_error


def stream_response(response: http.client.HTTPResponse, destination: Path) -> str:
    if response.headers.get_content_type() not in ALLOWED_TYPES:
        raise AcquisitionError("Unexpected CDC content type")
    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
        raise AcquisitionError("Unexpected CDC content encoding")
    length = response.headers.get("Content-Length")
    if length is not None and (not length.isascii() or not length.isdigit() or len(length) > 9):
        raise AcquisitionError("Malformed CDC content length")
    if length is not None and not len(HEADER) <= int(length) <= MAX_BYTES:
        raise AcquisitionError("CDC response is outside the byte limit")
    size = 0
    digest = hashlib.sha256()
    deadline = time.monotonic() + TRANSFER_TIMEOUT
    with destination.open("xb") as payload:
        while chunk := response.read1(64 * 1024):
            size += len(chunk)
            if size > MAX_BYTES:
                raise AcquisitionError("CDC response exceeded the byte limit")
            if time.monotonic() > deadline:
                raise TimeoutError("CDC transfer exceeded its time budget")
            payload.write(chunk)
            digest.update(chunk)
    if size < len(HEADER) or (length is not None and size != int(length)):
        raise AcquisitionError("CDC response is incomplete")
    return digest.hexdigest()


def download_once(dataset: str, destination: Path) -> tuple[str, str]:
    url = source_url(dataset)
    context = ssl.create_default_context(cafile=certifi.where())
    for redirect in range(MAX_REDIRECTS + 1):
        request_path = approved_url(url, dataset)
        connection = PublicHTTPSConnection(HOST, timeout=CONNECT_TIMEOUT, context=context)
        try:
            connection.request(
                "GET",
                request_path,
                headers={
                    "Accept-Encoding": "identity",
                    "User-Agent": "CardiometabolicHealthResearch/0.1",
                },
            )
            with connection.getresponse() as response:
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.headers.get("Location")
                    if not location or unsafe_url_text(location) or redirect == MAX_REDIRECTS:
                        raise AcquisitionError(
                            "CDC redirect is missing, unsafe, or exceeds the redirect limit"
                        )
                    url = urljoin(url, location)
                    approved_url(url, dataset)
                    continue
                if response.status in RETRY_STATUSES:
                    raise TimeoutError(f"CDC returned transient HTTP status {response.status}")
                if response.status != 200:
                    raise AcquisitionError(f"CDC returned HTTP status {response.status} for {dataset}")
                return stream_response(response, destination), url
        finally:
            connection.close()
    raise AcquisitionError("CDC redirect limit exceeded")


def download(dataset: str, destination: Path) -> tuple[str, str]:
    for attempt in range(1, 4):
        try:
            return download_once(dataset, destination)
        except ssl.SSLError:
            raise
        except (OSError, http.client.IncompleteRead):
            if attempt == 3:
                raise
            destination.unlink(missing_ok=True)
            LOG.warning("%s transient download failure, retry %d/2", dataset, attempt)
            time.sleep(attempt)
    raise AssertionError("Download attempts exhausted")


def read_source(path: Path, dataset: str, spec: dict) -> pd.DataFrame:
    size = path.stat().st_size
    if not len(HEADER) <= size <= MAX_BYTES or size % 80 != 0:
        raise AcquisitionError(f"{dataset} is outside the SAS XPORT record size contract")
    with path.open("rb") as payload:
        if payload.read(len(HEADER)) != HEADER:
            raise AcquisitionError(f"{dataset} lacks the SAS XPORT v5 header")
    try:
        frame = pd.read_sas(path, format="xport", encoding="latin-1")
    except (ValueError, TypeError, IndexError, OSError) as error:
        raise AcquisitionError(f"Cannot parse {dataset} as SAS XPORT") from error
    if len(frame) != spec["expected_rows"] or not frame.columns.is_unique:
        raise AcquisitionError(f"{dataset} row count or column uniqueness differs from the contract")
    missing_columns = set(spec["columns"]) - set(frame.columns)
    if missing_columns:
        raise AcquisitionError(f"{dataset} lacks required columns: {sorted(missing_columns)}")
    for column in spec["columns"]:
        values = frame[column]
        if not pd.api.types.is_numeric_dtype(values) or not np.isfinite(values.dropna()).all():
            raise AcquisitionError(f"{dataset}.{column} must contain finite numeric values or missing")
    seqn = frame["SEQN"]
    if seqn.isna().any() or not seqn.is_unique or not seqn.gt(0).all() or not seqn.mod(1).eq(0).all():
        raise AcquisitionError(f"{dataset}.SEQN must be non-null, unique, and a positive integer")
    return frame


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        temporary = Path(temp) / path.name
        temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temporary, path)


def verify_bundle(root: Path, dataset: str, spec: dict) -> tuple[dict, pd.DataFrame]:
    payload = local_path(root, "data", "raw", dataset, f"{dataset}.xpt")
    manifest_path = local_path(root, "data", "raw", dataset, "source.json")
    if not payload.is_file() or not manifest_path.is_file():
        raise AcquisitionError(f"{dataset} is missing its original file or manifest")
    if payload.stat().st_size > MAX_BYTES or manifest_path.stat().st_size > 32 * 1024:
        raise AcquisitionError(f"{dataset} original file or manifest exceeds the byte limit")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    with payload.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if (
        manifest.get("dataset") != dataset
        or manifest.get("url") != source_url(dataset)
        or manifest.get("dictionary_url") != source_url(dataset, "htm")
        or payload.stat().st_size != manifest.get("size_bytes")
        or digest != manifest.get("sha256")
    ):
        raise AcquisitionError(f"{dataset} original fails its size, hash or source verification")
    approved_url(manifest["retrieved_url"], dataset)
    frame = read_source(payload, dataset, spec)
    if frame.shape != (manifest.get("rows"), manifest.get("columns")):
        raise AcquisitionError(f"{dataset} original differs from the recorded shape")
    return manifest, frame


def ingest(root: Path) -> list[dict]:
    config = source_config(root)
    raw = local_path(root, "data", "raw")
    raw.mkdir(parents=True, exist_ok=True)
    for dataset, spec in config["datasets"].items():
        bundle = local_path(root, "data", "raw", dataset)
        if bundle.exists():
            LOG.info("%s found in immutable cache", dataset)
            continue
        with tempfile.TemporaryDirectory(dir=raw, prefix=".download-") as temp:
            stage = Path(temp) / dataset
            stage.mkdir()
            payload = stage / f"{dataset}.xpt"
            digest, retrieved_url = download(dataset, payload)
            frame = read_source(payload, dataset, spec)
            record = {
                "dataset": dataset,
                "institution": config["institution"],
                "title": spec["title"],
                "cycle": config["cycle"],
                "url": source_url(dataset),
                "retrieved_url": retrieved_url,
                "dictionary_url": source_url(dataset, "htm"),
                "downloaded_at": datetime.now(timezone.utc).isoformat(),
                "size_bytes": payload.stat().st_size,
                "sha256": digest,
                "format": "SAS XPORT v5",
                "rows": len(frame),
                "columns": len(frame.columns),
                "grain": "one row per survey participant in this component",
                "linkage_key": "SEQN",
                "eligible_population": spec["eligible"],
                "weights": spec["weights"],
                "use_restrictions": config["use_restrictions"],
                "data_use_url": config["data_use_url"],
                "validation": "verified_xport_and_schema",
            }
            atomic_json(stage / "source.json", record)
            # A complete existing bundle is a nonempty directory, so rename cannot replace it.
            try:
                stage.rename(bundle)
            except OSError as error:
                if error.errno not in {errno.EEXIST, errno.ENOTEMPTY} or not bundle.is_dir():
                    raise
                verify_bundle(root, dataset, spec)
            LOG.info("%s parsed: %d rows, %d columns", dataset, *frame.shape)
    return validate(root)


def verified_sources(root: Path) -> tuple[list[dict], dict[str, pd.DataFrame]]:
    manifests = []
    frames = {}
    for dataset, spec in source_config(root)["datasets"].items():
        manifest, frame = verify_bundle(root, dataset, spec)
        manifests.append(manifest)
        frames[dataset] = frame
    demo_keys = pd.Index(frames["DEMO_L"]["SEQN"])
    for dataset, frame in frames.items():
        if not frame["SEQN"].isin(demo_keys).all():
            raise AcquisitionError(f"{dataset} contains participant keys absent from DEMO_L")
    return manifests, frames


def validate(root: Path) -> list[dict]:
    manifests, _ = verified_sources(root)
    atomic_json(local_path(root, "data", "manifests", "sources.json"), {"sources": manifests})
    return manifests
