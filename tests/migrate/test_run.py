"""The whole command, answering its questions through the standard input."""

import io
import sys

import pytest

from jx import Catalog
from jx.cli import main
from jx.migrate import (
    CatalogFolder,
    ComponentRegistry,
    find_leftovers,
    jx_path,
    jx_relpath,
    run,
    transform_file,
)


@pytest.fixture
def project(tmp_path, monkeypatch):
    comp = tmp_path / "components"
    (comp / "common").mkdir(parents=True)
    (comp / "Card.jinja").write_text(
        '{#def title #}\n<div class="card">{{ title }} {{ content("footer") }}{{ content() }}</div>\n'
    )
    (comp / "Card.css").write_text(".card {}\n")
    (comp / "common" / "Form.jinja").write_text("<form>{{ content }}</form>\n")
    (comp / "Page.jinja").write_text(
        "{#def items #}\n"
        '<Card title="t">\n'
        '{% if _slot == "footer" %}F{% endif %}\n'
        "<common.Form>{{ items | length }}</common.Form>\n"
        '<ui:Alert message="m" />\n'
        "</Card>\n"
        '{% include "other.html" %}\n'
    )
    (comp / "Plain.jinja").write_text("<p>plain</p>\n")
    vendor = tmp_path / "vendor"
    vendor.mkdir()
    (vendor / "Alert.jinja").write_text("{#def message #}\n<b>{{ message | price }}</b>\n")
    (vendor / "Alert.js").write_text("alert()\n")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def answers(monkeypatch, project, *, apply="y"):
    lines = [
        "",  # no folder yet: asked again
        "nope",  # not a folder: asked again
        str(project / "components"),
        "",
        str(project / "vendor"),
        "ui",
        "",
        str(project / "components" / "Card.css"),  # a file: asked again
        str(project / "static"),
        "/assets",
        apply,
    ]
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(lines) + "\n"))


def test_migrates_a_project(project, monkeypatch, capsys):
    answers(monkeypatch, project)
    run()
    out = capsys.readouterr().out
    comp = project / "components"

    assert not list(comp.rglob("*.jinja"))
    assert not list((project / "vendor").rglob("*.jinja"))
    page = (comp / "Page.jx").read_text()
    assert page.startswith(
        '{#import "Card.jx" #}\n{#import "common/Form.jx" #}\n{#import "ui/Alert.jx" #}\n'
    )
    assert "{% fill footer %}F{% endfill %}" in page
    assert "<Form>{{ items | len }}</Form>" in page
    assert '<Alert message="m" />' in page
    assert "{% slot footer %}{% endslot %}" in (comp / "Card.jx").read_text()
    assert "{#css /assets/Card.css #}" in (comp / "Card.jx").read_text()
    assert (comp / "Plain.jx").read_text() == "<p>plain</p>\n"

    # the folder with a prefix: its components are in a subfolder
    alert = project / "vendor" / "ui" / "Alert.jx"
    assert "{#js /assets/ui/Alert.js #}" in alert.read_text()
    assert (project / "static" / "Card.css").exists()
    assert (project / "static" / "ui" / "Alert.js").exists()

    backups = list((project / "jx-backups").iterdir())
    assert len(backups) == 1
    assert len(list(backups[0].rglob("*.jinja"))) == 5

    assert "You must add at least one folder." in out
    assert "is not a valid directory" in out
    assert "exists but is not a directory" in out
    assert "(prefix: ui)" in out
    assert "Left to fix by hand (2):" in out
    assert f"{comp / 'Page.jx'}:10 - `{{% include %}}` is not supported" in out
    assert f"{alert}:3 - No filter named `price`" in out
    assert "Left to fix by hand:       2" in out
    assert "Moved into a subfolder:    1" in out
    assert "Migration complete!" in out
    assert "Fix the 2 thing(s) listed above" in out

    # what is left is what Jx itself reports
    (comp / "Page.jx").write_text(page.replace('{% include "other.html" %}\n', ""))
    catalog = Catalog(comp, filters={"price": str}, output=project / "out")
    catalog.add_folder(project / "vendor")
    html = catalog.render("Page.jx", items=[1, 2])
    assert "<form>2</form>" in html
    assert "<b>m</b>" in html


def test_dry_run_changes_nothing(project, monkeypatch, capsys):
    answers(monkeypatch, project)
    before = sorted(p.relative_to(project) for p in project.rglob("*") if p.is_file())
    run(dry_run=True)
    out = capsys.readouterr().out
    assert sorted(p.relative_to(project) for p in project.rglob("*") if p.is_file()) == before
    assert "(dry-run mode -- no files modified)" in out
    assert "Left to fix by hand (2):" in out


def test_answering_no_changes_nothing(project, monkeypatch, capsys):
    answers(monkeypatch, project, apply="n")
    run()
    assert "Aborted." in capsys.readouterr().out
    assert len(list(project.rglob("*.jinja"))) == 5
    assert not (project / "jx-backups").exists()


def test_without_backup(project, monkeypatch, capsys):
    answers(monkeypatch, project)
    run(backup=False)
    assert not (project / "jx-backups").exists()
    assert not list(project.rglob("*.jinja"))


def test_nothing_to_migrate(tmp_path, monkeypatch, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    lines = [str(empty), "", "", str(tmp_path / "static"), ""]
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(lines) + "\n"))
    run()
    out = capsys.readouterr().out
    assert "(no prefix)" in out
    assert "No components found. Nothing to migrate." in out


def test_nothing_left_to_fix(tmp_path, monkeypatch, capsys):
    comp = tmp_path / "components"
    comp.mkdir()
    (comp / "Card.jinja").write_text("<div>{{ content }}</div>\n")
    lines = [str(comp), "", "", str(tmp_path / "static"), "", "y"]
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(lines) + "\n"))
    monkeypatch.chdir(tmp_path)
    run()
    out = capsys.readouterr().out
    assert "Left to fix by hand:       0" in out
    assert "Left to fix by hand (" not in out
    assert "Fix the" not in out
    assert (comp / "Card.jx").read_text() == "<div>{{ content }}</div>\n"


def test_jx_migrate_command(project, monkeypatch, capsys):
    answers(monkeypatch, project)
    monkeypatch.setattr(sys, "argv", ["jx", "migrate", "--dry-run", "--no-backup"])
    main()
    assert "(dry-run mode -- no files modified)" in capsys.readouterr().out
    assert len(list(project.rglob("*.jinja"))) == 5


def test_jx_paths(tmp_path):
    from pathlib import Path

    assert jx_relpath(Path("common/Form.jinja"), "") == "common/Form.jx"
    assert jx_relpath(Path("Button.jinja"), "ui") == "ui/Button.jx"
    folder = CatalogFolder(path=tmp_path, prefix="ui")
    assert jx_path(tmp_path / "a" / "B.jinja", folder) == tmp_path / "ui" / "a" / "B.jx"


def test_leftovers_of_a_file_in_two_folders(tmp_path):
    """The file of the first folder is the one that counts, as in a catalog."""
    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir()
    two.mkdir()
    (one / "Card.jinja").write_text("{% include 'x' %}\n")
    (two / "Card.jinja").write_text("fine\n")
    folders = [CatalogFolder(path=one, prefix=""), CatalogFolder(path=two, prefix="")]
    registry = ComponentRegistry()
    changes = []
    for folder in folders:
        registry.add_folder(folder)
    for folder in folders:
        file = folder.path / "Card.jinja"
        change = transform_file(file, registry, "/static/")
        change.dest_path = jx_path(file, folder)
        changes.append(change)
    changes.append(transform_file(two / "Card.jinja", registry, "/static/"))  # no dest_path
    leftovers = find_leftovers(changes, folders)
    assert [(path, error.line) for path, error in leftovers] == [(one / "Card.jx", 1)]
