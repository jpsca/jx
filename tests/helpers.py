"""
Shared helpers: compile .jx files with the views compiler and render them
with the generated Python.
"""

import importlib.util
import os
import re
import subprocess
import sys
import sysconfig
from pathlib import Path

from jx.catalog import bundled_compiler


HERE = Path(__file__).resolve().parent
BIN = bundled_compiler()
# The real templates that build the Jx documentation site
JX_VIEWS = HERE / "fixtures" / "jx_docs_views"


# What Python warns when an extension module turns the GIL back on
RX_GIL_WARNING = re.compile(r"GIL\) has been enabled to load module '([^']+)'")


def free_threaded() -> bool:
    """Whether this Python was built without the GIL (a "3.14t" build)."""
    return bool(sysconfig.get_config_var("Py_GIL_DISABLED"))


def modules_that_enable_the_gil(package: str) -> list[str]:
    """The extension modules that turn the GIL on when `package` is imported,
    in a new process: in this one they are already imported, and Python
    warns only the first time."""
    env = {key: value for key, value in os.environ.items() if key != "PYTHON_GIL"}
    result = subprocess.run(
        [sys.executable, "-W", "always::RuntimeWarning", "-c", f"import {package}"],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )
    return list(dict.fromkeys(RX_GIL_WARNING.findall(result.stderr)))


def collapse(html: str) -> str:
    """Whitespace-insensitive: runs collapse, and none is kept between tags."""
    return re.sub(r">\s+<", "><", re.sub(r"\s+", " ", html)).strip()


def fake_compiler(tmp_path: Path, version_line: str, *lines: str) -> Path:
    """A program in the place of jxc: `--version` says `version_line`;
    anything else writes `lines` as its errors and fails."""
    program = tmp_path / "fake-jxc.py"
    program.write_text(
        "import sys\n"
        "if sys.argv[1:] == ['--version']:\n"
        f"    sys.stdout.buffer.write({(version_line + chr(10)).encode('utf-8')!r})\n"
        "    sys.exit(0)\n"
        f"sys.stderr.buffer.write({''.join(line + chr(10) for line in lines).encode('utf-8')!r})\n"
        "sys.exit(1)\n",
        encoding="utf-8",
    )
    if os.name == "nt":
        script = tmp_path / "fake-jxc.cmd"
        script.write_text(f'@"{sys.executable}" "{program}" %*\n')
    else:
        script = tmp_path / "fake-jxc"
        script.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{program}" "$@"\n')
        script.chmod(0o755)
    return script


def run_jxc(*folders: Path) -> subprocess.CompletedProcess:
    assert BIN is not None, "build the compiler first: make native"
    return subprocess.run([str(BIN), *map(str, folders)], capture_output=True, text=True)


def load_module(py_path: Path):
    spec = importlib.util.spec_from_file_location(f"gen_{py_path.stem}_{id(py_path)}", py_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Project:
    """
    A folder of .jx files compiled by the views compiler, with or without
    autoescape.
    """

    def __init__(self, root: Path, autoescape: bool = False):
        self.root = root
        self.autoescape = autoescape
        self.mini = root / "mini"
        self.mini.mkdir()

    def write(self, files: dict[str, str]) -> "Project":
        for name, source in files.items():
            p = self.mini / name
            p.parent.mkdir(parents=True, exist_ok=True)
            # as bytes: Windows would write `\r\n` for every `\n`
            p.write_bytes(source.encode("utf-8"))
        return self

    def compile(self) -> subprocess.CompletedProcess:
        if self.autoescape:
            return run_jxc(self.mini)  # the default: html, jx, xml
        return run_jxc("--autoescape=", self.mini)

    def render(self, template: str, globals=None, filters=None, **kwargs) -> str:
        result = self.compile()
        assert result.returncode == 0, result.stderr
        if filters:
            from jx import Catalog

            catalog = Catalog(self.mini, compiler=False, filters=filters, autoescape=self.autoescape)
            return catalog.render(template, globals=globals, **kwargs)
        mod = load_module(self.mini / (template[:-3] + ".py"))
        return mod.render(_globals=globals, **kwargs)
