"""The less common paths of the migration."""

import io
import sys
from pathlib import Path

from jx.migrate import (
    CatalogFolder,
    ComponentInfo,
    ComponentRegistry,
    add_auto_assets,
    find_slot_blocks,
    generate_imports_and_rename,
    migrate_slot_usage,
    run,
    update_asset_paths,
)


def info(rel_path: str = "Card.jinja", has_css: bool = False, has_js: bool = False):
    return ComponentInfo(
        jinjax_name="Card",
        file_path=Path("/c/Card.jinja"),
        rel_path=rel_path,
        prefix="",
        import_path="Card.jx",
        has_css=has_css,
        has_js=has_js,
    )


class TestSlotBlocks:
    def test_unclosed_block_is_left_alone(self):
        source = '{% if _slot == "a" %}never closed'
        assert find_slot_blocks(source) == []
        assert migrate_slot_usage(source) == (source, [])

    def test_nested_conditional_stays_in_the_fill(self):
        source = '{% if _slot == "a" %}{% if x %}1{% elif y %}2{% else %}3{% endif %}{% endif %}'
        result, _ = migrate_slot_usage(source)
        assert result == "{% fill a %}{% if x %}1{% elif y %}2{% else %}3{% endif %}{% endfill %}"

    def test_two_else(self):
        source = '{% if _slot == "a" %}A{% else %}D{% else %}E{% endif %}'
        (block,) = find_slot_blocks(source)
        assert [(b.name, b.body) for b in block.branches] == [("a", "A")]
        assert block.default_body == "E"

    def test_branches_after_the_else(self):
        source = (
            '{% if _slot == "a" %}A{% else %}D{% elif _slot == "b" %}B{% else %}E{% endif %}'
        )
        (block,) = find_slot_blocks(source)
        assert [(b.name, b.body) for b in block.branches] == [("a", "A"), ("b", "B")]
        assert block.default_body == "E"


class TestAutoAssets:
    def test_css_and_js_already_declared_with_their_url(self):
        source = "{#css /static/Card.css #}\n{#js /static/Card.js #}\n<div></div>"
        card = info(has_css=True, has_js=True)
        assert add_auto_assets(source, card, "/static/") == source

    def test_declared_by_the_name_of_the_file(self):
        source = "{#css Form.css #}\n{#js Form.js #}\n<form></form>"
        form = info(rel_path="common/Form.jinja", has_css=True, has_js=True)
        assert add_auto_assets(source, form, "/static/") == source

    def test_at_the_top_when_there_is_nothing_else(self):
        result = add_auto_assets("<div></div>", info(has_css=True), "/static/")
        assert result == "{#css /static/Card.css #}\n<div></div>"

    def test_after_the_last_declaration_whatever_its_order(self):
        source = "{#js other.js #}\n{#css other.css #}\n<div></div>"
        result = add_auto_assets(source, info(has_css=True), "/static/")
        assert result == "{#js other.js #}\n{#css other.css #}\n{#css /static/Card.css #}\n<div></div>"

    def test_after_a_declaration_that_ends_the_file(self):
        source = "{#css other.css #}"
        result = add_auto_assets(source, info(has_js=True), "/static/")
        assert result == "{#css other.css #}{#js /static/Card.js #}\n"

    def test_after_the_imports(self):
        source = '{#import "a.jx" #}\n{#import "b.jx" as B #}\n<A /><B />'
        result = add_auto_assets(source, info(has_css=True), "/static/")
        assert result == (
            '{#import "a.jx" #}\n{#import "b.jx" as B #}\n{#css /static/Card.css #}\n<A /><B />'
        )

    def test_after_an_import_that_ends_the_file(self):
        source = '{#import "a.jx" #}'
        result = add_auto_assets(source, info(has_css=True), "/static/")
        assert result == '{#import "a.jx" #}{#css /static/Card.css #}\n'


def test_empty_asset_path_is_dropped():
    result = update_asset_paths("{#css a.css, , b.css #}", info(), "/static/")
    assert result == "{#css /static/a.css, /static/b.css #}"


class TestImports:
    def registry(self, tmp_path, files):
        for name in files:
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x")
        registry = ComponentRegistry()
        registry.add_folder(CatalogFolder(path=tmp_path, prefix=""))
        return registry

    def test_already_imported_with_another_name(self, tmp_path):
        registry = self.registry(tmp_path, ["common/Form.jinja", "Card.jinja"])
        source = '{#import "common/Form.jx" as F #}\n{#import "Card.jx" #}\n<common.Form /><Card />'
        result, warnings = generate_imports_and_rename(source, tmp_path / "p.jinja", registry)
        assert result == '{#import "common/Form.jx" as F #}\n{#import "Card.jx" #}\n<F /><Card />'
        assert warnings == []

    def test_two_components_with_the_same_name(self, tmp_path):
        registry = self.registry(tmp_path, ["common/Form.jinja", "other/Form.jinja"])
        source = "<common.Form /><other.Form></other.Form>"
        result, warnings = generate_imports_and_rename(source, tmp_path / "p.jinja", registry)
        assert result == (
            '{#import "common/Form.jx" as Commonform #}\n'
            '{#import "other/Form.jx" as Otherform #}\n'
            "<Commonform /><Otherform></Otherform>"
        )
        assert warnings == [
            "Alias collision for 'Form': ['common.Form', 'other.Form']. Using qualified names."
        ]

    def test_the_same_component_written_in_two_ways_is_not_a_collision(self, tmp_path):
        registry = self.registry(tmp_path, ["common/Form.jinja"])
        source = "<common.Form /><Common.Form />"
        result, warnings = generate_imports_and_rename(source, tmp_path / "p.jinja", registry)
        assert result == '{#import "common/Form.jx" #}\n<Form /><Form />'
        assert warnings == []

    def test_index_file_keeps_the_name_of_its_folder(self, tmp_path):
        registry = self.registry(tmp_path, ["tab/index.jinja"])
        result, _ = generate_imports_and_rename("<Tab />", tmp_path / "p.jinja", registry)
        assert result == '{#import "tab/index.jx" as Tab #}\n<Tab />'


def test_overlapping_folders_and_warnings(tmp_path, monkeypatch, capsys):
    comp = tmp_path / "components"
    for name in ["common/Form.jinja", "other/Form.jinja"]:
        (comp / name).parent.mkdir(parents=True, exist_ok=True)
        (comp / name).write_text("<form></form>\n")
    (comp / "Page.jinja").write_text("<common.Form /><other.Form />\n")
    lines = [str(comp), "", str(comp / "common"), "", "", str(tmp_path / "static"), "", "y"]
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n".join(lines) + "\n"))
    monkeypatch.chdir(tmp_path)
    run(backup=False)
    out = capsys.readouterr().out
    assert "! WARNING: Alias collision for 'Form'" in out
    assert "Warnings (1):" in out
    assert "Page.jinja: Alias collision for 'Form'" in out
    assert "renamed 3 file(s) to .jx" in out
    assert sorted(p.name for p in comp.rglob("*.jx")) == ["Form.jx", "Form.jx", "Page.jx"]
    assert not list(comp.rglob("*.jinja"))
