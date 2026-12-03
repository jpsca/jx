"""
The `jx` command: `check`, `info` and `parse`.
"""

import io
import json
import subprocess
import sys
import textwrap

import pytest

from jx import Catalog
from jx.cli import _is_file_path, _load_module_from_file, load_catalog, main


def run(monkeypatch, *argv: str) -> int:
    """Run `jx` with these arguments and return its exit code."""
    monkeypatch.setattr(sys, "argv", ["jx", *argv])
    with pytest.raises(SystemExit) as exit_info:
        main()
    return exit_info.value.code


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A folder with components and a `setup.py` that has their catalog."""
    components = tmp_path / "components"
    components.mkdir()
    (components / "button.jx").write_text("{#def text #}\n<button>{{ text }}</button>")
    (tmp_path / "setup.py").write_text(textwrap.dedent(
        """
        from pathlib import Path
        from jx import Catalog

        catalog = Catalog(Path(__file__).parent / "components")

        class Docs:
            catalog = catalog

        docs = Docs()
        """
    ))
    monkeypatch.chdir(tmp_path)
    return tmp_path


# load_catalog


def test_is_file_path():
    assert _is_file_path("docs/docs.py")
    assert _is_file_path("docs.py")
    assert _is_file_path("some/module")
    assert not _is_file_path("myapp.setup")


def test_load_catalog_from_a_file(project):
    assert isinstance(load_catalog("setup.py:catalog"), Catalog)
    assert isinstance(load_catalog(f"{project}/setup.py:docs.catalog"), Catalog)


def test_load_catalog_from_a_module(project, monkeypatch):
    monkeypatch.syspath_prepend(str(project))
    monkeypatch.delitem(sys.modules, "setup", raising=False)
    assert isinstance(load_catalog("setup:catalog"), Catalog)
    assert isinstance(load_catalog("setup:docs.catalog"), Catalog)


@pytest.mark.parametrize("path, said", [
    ("no_colon", "Invalid catalog path 'no_colon'"),
    ("nonexistent_module_xyz:catalog", "Could not import module 'nonexistent_module_xyz'"),
    ("jx:nonexistent_attr", "Could not resolve 'nonexistent_attr' in module 'jx'"),
    ("jx:Catalog.nope", "Could not resolve 'Catalog.nope' in module 'jx'"),
    ("nope/missing.py:catalog", "File not found: 'nope/missing.py'"),
    ("setup.py:nope", "Could not resolve 'nope' in module 'setup.py'"),
])
def test_load_catalog_errors(project, capsys, path, said):
    with pytest.raises(SystemExit) as exit_info:
        load_catalog(path)
    assert exit_info.value.code == 1
    assert said in capsys.readouterr().out


def test_load_module_from_a_file_that_is_not_python(tmp_path, capsys):
    bad_file = tmp_path / "not_python.txt"
    bad_file.write_text("not a python file")
    with pytest.raises(SystemExit) as exit_info:
        _load_module_from_file(str(bad_file))
    assert exit_info.value.code == 1
    assert "Cannot load module" in capsys.readouterr().out


# The commands


def test_no_command(monkeypatch, capsys):
    assert run(monkeypatch) == 1
    assert "usage: jx" in capsys.readouterr().out


def test_check(project, monkeypatch, capsys):
    assert run(monkeypatch, "check", "setup.py:catalog") == 0
    out = capsys.readouterr().out
    assert "✓ button.jx - OK" in out
    assert "1 component checked, 0 errors" in out
    # nothing is compiled next to the components
    assert sorted(p.name for p in (project / "components").iterdir()) == ["button.jx"]


def test_check_with_errors(project, monkeypatch, capsys):
    (project / "components" / "card.jx").write_text(
        '{#import "buton.jx" as Button #}\n<Button text="a" />'
    )
    assert run(monkeypatch, "check", "setup.py:catalog") == 1
    assert "(did you mean 'button.jx'?)" in capsys.readouterr().out


def test_check_json(project, monkeypatch, capsys):
    (project / "components" / "card.jx").write_text("<div><Buton /></div>")
    assert run(monkeypatch, "check", "--format", "json", "setup.py:catalog") == 1
    result = json.loads(capsys.readouterr().out)
    assert result["checked"] == 2
    (error,) = result["errors"]
    assert error["file"] == "card.jx"
    assert error["abs_path"] == str(project / "components" / "card.jx")
    assert (error["line"], error["col"]) == (1, 5)
    assert error["suggestion"] == "button.jx"


def test_info(project, monkeypatch, capsys):
    assert run(monkeypatch, "info", "setup.py:catalog") == 0
    assert capsys.readouterr().out.splitlines() == [
        "components: 1",
        "folders:",
        f"  {project / 'components'}",
    ]


def test_info_json(project, monkeypatch, capsys):
    assert run(monkeypatch, "info", "--format", "json", "setup.py:catalog") == 0
    result = json.loads(capsys.readouterr().out)
    assert result["folders"] == [{"path": str(project / "components")}]
    assert result["components"] == ["button.jx"]


def test_parse(project, monkeypatch, capsys):
    source = '{#import "./button.jx" as Button #}\n<div>\n  <Button text="Hi" />\n</div>\n'
    page = project / "components" / "page.jx"
    page.write_text(source)

    assert run(monkeypatch, "parse", str(page)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["name"] == str(page)
    (imp,) = result["imports"]
    assert source[imp["path_start"]:imp["path_end"]] == "./button.jx"
    (tag,) = result["tags"]
    assert source[tag["start"]:tag["end"]] == '<Button text="Hi" />'


def test_parse_text(project, monkeypatch, capsys):
    page = project / "components" / "page.jx"
    page.write_text('{#import "./button.jx" as Button #}\n<div>\n  <Button text="Hi" />\n</div>\n')
    assert run(monkeypatch, "parse", "--format", "text", str(page)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "import ./button.jx as Button",
        "3: <Button>",
    ]


def test_parse_with_an_error(project, monkeypatch, capsys):
    page = project / "components" / "broken.jx"
    page.write_text('{#import "./a.jx" as A #}\n<div>\n  <A>\n</div>\n')

    assert run(monkeypatch, "parse", str(page)) == 1
    result = json.loads(capsys.readouterr().out)
    assert [imp["name"] for imp in result["imports"]] == ["A"]
    assert result["tags"] == []
    assert result["errors"] == [{"message": "Unclosed `<A>`", "line": 3, "col": 2}]

    # the same exit code in both formats
    assert run(monkeypatch, "parse", "--format", "text", str(page)) == 1
    assert capsys.readouterr().out.splitlines() == [
        "import ./a.jx as A",
        "3: Unclosed `<A>`",
    ]


def test_parse_stdin(project, monkeypatch, capsys):
    """An editor's text that was not saved: the path is only its name."""
    monkeypatch.setattr(sys, "stdin", io.StringIO('{#import "./a.jx" as A #}\n<A />\n'))
    assert run(monkeypatch, "parse", "never-written.jx", "--stdin") == 0
    result = json.loads(capsys.readouterr().out)
    assert result["name"] == "never-written.jx"
    assert [t["name"] for t in result["tags"]] == ["A"]


def test_parse_custom_tags(project, monkeypatch, capsys):
    page = project / "components" / "page.jx"
    page.write_text('{% cache "k" %}<Card />{% endcache %}')
    assert run(monkeypatch, "parse", str(page)) == 1
    capsys.readouterr()
    assert run(monkeypatch, "parse", "--tags", "cache, frame", str(page)) == 0
    assert [t["name"] for t in json.loads(capsys.readouterr().out)["tags"]] == ["Card"]


def test_parse_file_not_found(project, monkeypatch, capsys):
    assert run(monkeypatch, "parse", "nope/missing.jx") == 1
    assert "File not found" in capsys.readouterr().out


def test_parse_file_that_is_not_utf8(project, monkeypatch, capsys):
    page = project / "components" / "binary.jx"
    page.write_bytes(b"<div>\xff\xfe</div>")
    assert run(monkeypatch, "parse", str(page)) == 1
    assert "not valid UTF-8" in capsys.readouterr().out


def test_python_m_jx(project):
    result = subprocess.run(
        [sys.executable, "-m", "jx", "check", "setup.py:catalog"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "1 component checked, 0 errors" in result.stdout


def test_python_m_jx_reads_and_writes_utf8(project):
    """Whatever the encoding of the system is: an editor sends the source
    as UTF-8 and reads the answer as UTF-8."""
    source = '{#import "./a.jx" as A #}\nñandú <A title="año" />\n'
    result = subprocess.run(
        [sys.executable, "-m", "jx", "parse", "ñandú.jx", "--stdin"],
        input=source.encode("utf-8"),
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    found = json.loads(result.stdout.decode("utf-8"))
    assert found["name"] == "ñandú.jx"
    # counted in characters: `ñandú ` is 6, and 8 in another encoding
    assert [(tag["name"], tag["start"]) for tag in found["tags"]] == [("A", 32)]
