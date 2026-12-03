"""Compiles `jxc`, the compiler of the components (`src/jx/_native/`), with
Free Pascal.

An editable install gets `jxc` next to the package's modules, for this
machine. A wheel gets it from `build/native-<system>-<cpu>/`, so a wheel for
another CPU leaves the editable install alone: `JX_FPC` names the compiler,
for example an ARM64 cross compiler, and the wheel is tagged for the system
and the CPU that compiler targets (`fpc -iTO`, `fpc -iTP`).

    JX_FPC=/path/to/fpc-aarch64 uv build --wheel

`make native` compiles it again after a change to the Pascal sources: an
editable install doesn't.
"""
import importlib.util
import os
import re
import shutil
import subprocess
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


# (fpc -iTO, fpc -iTP): the system and the CPU jxc is built for
TARGETS = {
    ("linux", "x86_64"),
    ("linux", "aarch64"),
    ("darwin", "x86_64"),
    ("darwin", "aarch64"),
    ("win64", "x86_64"),
}

# The oldest macOS jxc is built to run on, by CPU (fpc -WM)
MACOS_MIN = {
    "x86_64": "10.13",
    "aarch64": "11.0",
}


def fpc_info(fpc: str, what: str) -> str:
    """What `fpc -i<what>` prints: `TO` is the system it targets, `TP` the CPU."""
    return subprocess.run(
        [fpc, f"-i{what}"], check=True, capture_output=True, text=True
    ).stdout.strip()


def macos_min(binary: Path) -> str:
    """The oldest macOS that runs `binary`, as its header says: `11.0`."""
    otool = shutil.which("otool")
    if not otool:
        raise RuntimeError("tagging the Jx wheel needs otool (the Xcode tools)")
    header = subprocess.run(
        [otool, "-l", str(binary)], check=True, capture_output=True, text=True
    ).stdout
    # LC_BUILD_VERSION says `minos`, the older LC_VERSION_MIN_MACOSX `version`
    m = re.search(r"LC_BUILD_VERSION.*?\bminos (\d+)\.(\d+)", header, re.S) or re.search(
        r"LC_VERSION_MIN_MACOSX.*?\bversion (\d+)\.(\d+)", header, re.S
    )
    if not m:
        raise RuntimeError(f"{binary} doesn't say which macOS it needs")
    return f"{m.group(1)}.{m.group(2)}"


def platform_tag(system: str, cpu: str, binary: Path) -> str:
    """The platform of the wheel that has `binary`."""
    if system == "linux":
        # jxc is a static executable: it needs no glibc, so any Linux runs it
        return f"manylinux_2_17_{cpu}"
    if system == "darwin":
        major, minor = macos_min(binary).split(".")
        return f"macosx_{major}_{minor}_{'arm64' if cpu == 'aarch64' else cpu}"
    return "win_amd64"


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
        fpc = os.environ.get("JX_FPC") or shutil.which("fpc")
        if not fpc:
            raise RuntimeError("building Jx needs Free Pascal >= 3.2.2 (fpc)")
        fpc = str(Path(fpc).resolve()) if os.sep in fpc else fpc
        system, cpu = fpc_info(fpc, "TO"), fpc_info(fpc, "TP")
        if (system, cpu) not in TARGETS:
            built_for = ", ".join(f"{s} {c}" for s, c in sorted(TARGETS))
            raise RuntimeError(f"Jx builds for {built_for}; not for {system} {cpu}")

        root = Path(self.root)
        build = load_build(root)
        name = build.binary_name(system)
        if version == "editable":
            out = root / "src" / "jx" / "_native"  # run from here
        else:
            out = root / "build" / f"native-{system}-{cpu}"
            out.mkdir(parents=True, exist_ok=True)
        options = [f"-WM{MACOS_MIN[cpu]}"] if system == "darwin" else []
        compiler = build.build(
            out / name, fpc=fpc, version=self.metadata.version, options=options
        )

        if version != "editable":
            build_data["force_include"][str(compiler)] = f"jx/_native/{name}"
        build_data["pure_python"] = False
        build_data["tag"] = f"py3-none-{platform_tag(system, cpu, compiler)}"
