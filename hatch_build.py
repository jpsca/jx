"""Compiles `jxc`, the compiler of the components (`src/jx/_native/`), with
Free Pascal.

An editable install gets `jxc` next to the package's modules, for this
machine. A wheel gets it from `build/native-<cpu>/`, so a wheel for another
CPU leaves the editable install alone: `JX_FPC` names the compiler, for
example an ARM64 cross compiler, and the wheel is tagged for the CPU that
compiler targets (`fpc -iTP`).

    JX_FPC=/path/to/fpc-aarch64 uv build --wheel

`make native` compiles it again after a change to the Pascal sources: an
editable install doesn't.
"""
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


# fpc -iTP -> the wheel's platform tag
CPUS = {
    "x86_64": "x86_64",
    "aarch64": "aarch64",
}


def load_build(root: Path):
    """`src/jx/_native/build.py`, loaded by path: the package isn't
    installed while it is being built."""
    path = root / "src" / "jx" / "_native" / "build.py"
    spec = importlib.util.spec_from_file_location("jx_native_build", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"can't load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict) -> None:
        if not sys.platform.startswith("linux"):
            raise RuntimeError("Jx builds only on Linux")

        fpc = os.environ.get("JX_FPC") or shutil.which("fpc")
        if not fpc:
            raise RuntimeError("building Jx needs Free Pascal >= 3.2.2 (fpc)")
        fpc = str(Path(fpc).resolve()) if os.sep in fpc else fpc
        cpu = subprocess.run(
            [fpc, "-iTP"], check=True, capture_output=True, text=True
        ).stdout.strip()
        if cpu not in CPUS:
            raise RuntimeError(f"Jx builds for {', '.join(CPUS)}, not {cpu}")

        root = Path(self.root)
        build = load_build(root)
        if version == "editable":
            out = root / "src" / "jx" / "_native"  # run from here
        else:
            out = root / "build" / f"native-{cpu}"
            out.mkdir(parents=True, exist_ok=True)
        compiler = build.build(out / "jxc", fpc=fpc, version=self.metadata.version)

        if version != "editable":
            build_data["force_include"][str(compiler)] = "jx/_native/jxc"
        build_data["pure_python"] = False
        # jxc is a static executable: it needs no glibc, so any Linux runs it
        build_data["tag"] = f"py3-none-manylinux_2_17_{CPUS[cpu]}"
