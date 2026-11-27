"""Install and verify the locked CRAN macOS ARM64 library locally."""

import hashlib
import json
import platform
import re
import ssl
import subprocess
import tempfile
from pathlib import Path
from urllib.request import HTTPRedirectHandler, HTTPSHandler, build_opener

import certifi

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "statistics/r-macos-arm64.lock"
CRAN = "https://cran.r-project.org/bin/macosx/big-sur-arm64/contrib/4.5/"
LIMIT = 32 * 1024 * 1024


class FixedOrigin(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect downloading a locked CRAN archive")


def r_version():
    return subprocess.check_output(  # nosec B603 B607
        ["Rscript", "--vanilla", "-e", "cat(as.character(getRversion()))"],
        text=True, timeout=15,
    )


def setup():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    if (
        platform.system() != "Darwin" or platform.machine() != "arm64"
        or lock["repository"] != CRAN or r_version() != lock["r_version"]
    ):
        raise SystemExit("The binary lock requires R 4.5.0 on macOS ARM64.")
    library = ROOT / ".r-library"
    if library.is_symlink():
        raise ValueError("Refusing a symbolic link for the R package library")
    library.mkdir(exist_ok=True)
    opener = build_opener(FixedOrigin(), HTTPSHandler(context=ssl.create_default_context(
        cafile=certifi.where()
    )))
    with tempfile.TemporaryDirectory(prefix="nhanes-cran-") as tmp:
        files = []
        for item in lock["packages"]:
            filename = item["archive"]
            if re.fullmatch(r"[A-Za-z0-9]+_[0-9.-]+\.tgz", filename) is None:
                raise ValueError("Invalid locked archive name")
            with opener.open(CRAN + filename, timeout=20) as response:  # nosec B310
                content = response.read(LIMIT + 1)
            if len(content) > LIMIT or hashlib.sha256(content).hexdigest() != item["sha256"]:
                raise ValueError(f"CRAN archive hash or size mismatch for {filename}")
            path = Path(tmp) / filename
            path.write_bytes(content)
            files.append(path)
        subprocess.run(  # nosec B603 B607
            ["Rscript", "--vanilla", "-e",
             'a <- commandArgs(TRUE); install.packages(a[-1], lib=a[1], repos=NULL, type="binary")',
             str(library), *map(str, files)],
            check=True, timeout=120,
        )
    checked = dict(lock["bundled_packages"])
    for item in lock["packages"]:
        ver = item["archive"].split("_")[1].removesuffix(".tgz").replace("-", ".")
        checked[item["name"]] = ver
    subprocess.run(  # nosec B603 B607
        ["Rscript", "--vanilla", "-e",
         'a <- commandArgs(TRUE); .libPaths(c(a[1], .Library)); '
         'for (pair in strsplit(a[-1], "=")) { '
         'actual <- as.character(packageVersion(pair[1])); '
         'if (actual != pair[2]) stop(pair[1], ": ", actual, " != ", pair[2]); '
         'cat(pair[1], actual, "\n") }',
         str(library), *(f"{name}={version}" for name, version in checked.items())],
        check=True, timeout=30,
    )


if __name__ == "__main__":
    setup()
