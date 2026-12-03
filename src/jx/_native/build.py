"""Compiles `jxc`, the compiler of the components, with Free Pascal (3.2.2
or later). It is a program of its own, run when the components change: see
`jx.catalog`.

    uv run python src/jx/_native/build.py   # next to this file, for this machine
    make native                             # the same

`JX_FPC` names another compiler, for example a cross compiler for ARM64;
the binary is built for the CPU that compiler targets.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as installed_version
from pathlib import Path


HERE = Path(__file__).parent


def build(out: Path = HERE / "jxc", fpc: str | None = None, version: str = "dev") -> Path:
    """Compile the compiler to `out` and return its path. It is a static
    executable: it links no library. `jxc --version` says `version`."""
    fpc = fpc or os.environ.get("JX_FPC") or shutil.which("fpc")
    if not fpc:
        raise RuntimeError("building jxc needs Free Pascal (fpc)")
    with tempfile.TemporaryDirectory() as units:
        result = subprocess.run(
            [
                fpc,
                f"@{HERE / 'jxc.cfg'}",
                f"-Fu{HERE}",
                f"-FU{units}",
                f"-o{out}",
                str(HERE / "jxc.lpr"),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env={**os.environ, "JXC_VERSION": version},
        )
    # what fpc says (each unit, the linking, the warnings), success or not
    print(result.stdout, end="", file=sys.stderr)
    if result.returncode != 0:
        raise RuntimeError(f"fpc could not compile jxc:\n{result.stdout}")
    return out


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    try:
        version = installed_version("jx")
    except PackageNotFoundError:
        version = "dev"
    print(build(out / "jxc", version=version))
