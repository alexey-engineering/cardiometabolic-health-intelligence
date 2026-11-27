"""Execute the committed notebooks in local IPC kernels and save inspected copies."""

import argparse
import tempfile
from pathlib import Path

import nbformat
from jupyter_client import KernelManager
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for source in sorted((ROOT / "notebooks").glob("*.ipynb")):
        with tempfile.TemporaryDirectory(prefix="nhanes-nb-") as temp:
            book = nbformat.read(source, as_version=4)
            kernel = KernelManager(transport="ipc", kernel_name="cardiometabolic",
                                   connection_file=str(Path(temp) / "connection.json"))
            client = NotebookClient(book, km=kernel, timeout=90)
            client.execute(cwd=str(ROOT), cleanup_kc=True)
            nbformat.write(book, args.output / source.name)
            print(f"Executed {source.name}")


if __name__ == "__main__":
    main()
