"""
The checker and the inspection tools: `check_all`, `catalog_info` and
`parse_source`, and what they print.
"""

import json

import pytest

import jx.tools
from jx import Catalog
from jx.catalog import MODULE_FORMAT
from jx.tools import (
    CheckError,
    catalog_info,
    char_col,
    check,
    check_all,
    format_error,
    get_compiler,
    info,
    list_components,
    parse_source,
    relpath_to_tag,
    suggest_component,
    suggest_tag,
)

from .helpers import BIN


BUTTON = "{#def text: str, size: int = 1 #}\n<button>{{ text }}</button>"


def write(folder, files):
    for name, source in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return folder


def fake_compiler(tmp_path, *lines: str):
    """A compiler that says the right version and then fails with `lines`."""
    script = tmp_path / "fake-jxc"
    said = "\n".join(f"echo '{line}' >&2" for line in lines)
    script.write_text(
        "#!/bin/sh\n"
        f'if [ "$1" = "--version" ]; then echo "jxc 9 (module format {MODULE_FORMAT})"; exit 0; fi\n'
        f"{said}\nexit 1\n"
    )
    script.chmod(0o755)
    return script


# Helpers


def test_the_compiler_is_the_one_of_the_catalog(tmp_path):
    fake = fake_compiler(tmp_path)
    assert get_compiler(Catalog(compiler=fake)) == str(fake)
    assert get_compiler(Catalog(compiler=False)) == str(BIN)
    assert get_compiler() == str(BIN)


def test_no_compiler(monkeypatch):
    monkeypatch.setattr(jx.tools, "find_compiler", lambda: None)
    with pytest.raises(FileNotFoundError, match="No views compiler"):
        get_compiler(Catalog(compiler=False))


def test_list_components(tmp_path):
    first = write(tmp_path / "first", {"card.jx": "1", "ui/close-btn.jx": "x"})
    second = write(tmp_path / "second", {"card.jx": "2", "alert.jx": "a"})
    (second / "folder.jx").mkdir()
    catalog = Catalog(first, compiler=False)
    catalog.add_folder(second)

    components = list_components(catalog)
    assert list(components) == ["alert.jx", "card.jx", "ui/close-btn.jx"]
    # the folder added first wins, as when rendering
    assert components["card.jx"] == first.resolve() / "card.jx"


def test_char_col():
    lines = ["añó <X />".encode(), b"<Y />"]
    assert char_col(lines, 1, 1) == 0
    # `ñ` and `ó` are two bytes each
    assert char_col(lines, 1, 7) == 4
    assert char_col(lines, 2, 3) == 2
    assert char_col(lines, 9, 3) == 0
    assert char_col([], 1, 1) == 0


def test_relpath_to_tag():
    assert relpath_to_tag("button.jx") == "Button"
    assert relpath_to_tag("ui/close-btn.jx") == "CloseBtn"
    assert relpath_to_tag("form_input.jx") == "FormInput"
    assert relpath_to_tag("sitemap.xml.jx") == "Sitemap"
    # no valid name: it is not a component to suggest
    assert relpath_to_tag("404.jx") == ""


def test_suggest_component():
    components = {"button.jx", "card.jx", "layout.jx"}
    assert suggest_component("buton.jx", components) == "button.jx"
    assert suggest_component("crad.jx", components) == "card.jx"
    assert suggest_component("xyz123.jx", components) is None


def test_suggest_tag():
    components = {"button.jx", "card.jx", "ui/close-btn.jx"}
    # a name the file imports, with a typo
    assert suggest_tag("Buttn", {"Button", "Card"}, components) == "Button"
    # a component nobody imported: the file to import
    assert suggest_tag("CloseBtn", {"Button"}, components) == "ui/close-btn.jx"
    assert suggest_tag("Crad", set(), components) == "card.jx"
    assert suggest_tag("XYZ123", {"Button"}, components) is None
    # a file that gives no name is not suggested for any tag
    assert suggest_tag("X", set(), {"404.jx", "_.jx"}) is None


def test_format_error():
    assert format_error(CheckError("card.jx", 5, "Boom")) == "card.jx:5 - Boom"
    assert format_error(CheckError("card.jx", None, "Boom")) == "card.jx - Boom"
    assert (
        format_error(CheckError("card.jx", 5, "Unknown", suggestion="Button"))
        == "card.jx:5 - Unknown (did you mean 'Button'?)"
    )


# check_all


def test_check_all_valid(tmp_path):
    write(tmp_path, {
        "button.jx": BUTTON,
        "card.jx": '{#import "button.jx" as Button #}\n<div><Button text="OK" /></div>',
    })
    assert check_all(Catalog(tmp_path)) == ([], 2)


def test_check_all_writes_nothing(tmp_path):
    write(tmp_path, {"button.jx": BUTTON})
    output = tmp_path / "build"
    check_all(Catalog(tmp_path, output=output))
    assert not output.exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["button.jx"]


def test_check_all_empty(tmp_path):
    assert check_all(Catalog(tmp_path)) == ([], 0)
    assert check_all(Catalog()) == ([], 0)


def test_check_all_uses_the_options_of_the_catalog(tmp_path):
    write(tmp_path, {"a.jx": "{% shout %}hi{% endshout %}"})
    errors, _ = check_all(Catalog(tmp_path))
    assert "Unknown statement `{% shout %}`" in errors[0].message
    tags = {"shout": lambda *, caller, template: caller().upper()}
    assert check_all(Catalog(tmp_path, tags=tags)) == ([], 1)


def test_unknown_import(tmp_path):
    write(tmp_path, {
        "button.jx": BUTTON,
        "card.jx": '\n{#import "buton.jx" as Button #}\n<Button text="a" />',
    })
    errors, checked = check_all(Catalog(tmp_path))
    assert checked == 2
    assert len(errors) == 1
    error = errors[0]
    assert error.file == "card.jx"
    assert error.abs_path == str(tmp_path / "card.jx")
    assert (error.line, error.col) == (2, 0)
    assert error.message == "Cannot find `buton.jx` in any of the folders"
    assert error.suggestion == "button.jx"


def test_unknown_import_without_a_suggestion(tmp_path):
    write(tmp_path, {
        "button.jx": BUTTON,
        "card.jx": '{#import "xyz123.jx" as Thing #}\n<Thing />',
    })
    errors, _ = check_all(Catalog(tmp_path))
    assert errors[0].suggestion is None


def test_unknown_relative_import(tmp_path):
    """The suggestion is a path from the folder, as the absolute ones."""
    other = write(tmp_path / "other", {"x.jx": "x"})
    main = write(tmp_path / "main", {
        "ui/button.jx": BUTTON,
        "ui/card.jx": '{#import "./buton.jx" as Button #}\n<Button text="a" />',
    })
    catalog = Catalog(other)
    catalog.add_folder(main)
    errors, _ = check_all(catalog)
    assert len(errors) == 1
    assert errors[0].file == "ui/card.jx"
    assert errors[0].message.startswith("Cannot find `./buton.jx`")
    assert errors[0].suggestion == "ui/button.jx"


def test_component_not_imported(tmp_path):
    write(tmp_path, {
        "button.jx": BUTTON,
        "ui/close-btn.jx": "<i>x</i>",
        "page.jx": (
            '{#import "button.jx" as Button #}\n'
            "<p>\n"
            '  <Buton text="a" />\n'
            "  <CloseBtn />\n"
            "  <Xyz123 />\n"
            "</p>"
        ),
    })
    errors, _ = check_all(Catalog(tmp_path))
    assert [(e.line, e.col, e.suggestion) for e in errors] == [
        (3, 2, "Button"),
        (4, 2, "ui/close-btn.jx"),
        (5, 2, None),
    ]
    assert errors[0].message.startswith("Component `Buton` is not imported")


def test_calls_are_checked(tmp_path):
    write(tmp_path, {
        "button.jx": BUTTON,
        "page.jx": (
            '{#import "button.jx" as Button #}\n'
            "<Button />\n"
            '<Button text="a" size="big" />'
        ),
    })
    errors, _ = check_all(Catalog(tmp_path))
    assert [(e.line, e.message) for e in errors] == [
        (2, "`<Button>` needs the argument `text` (button.jx)"),
        (3, "`size` of `<Button>` expects int, got str (button.jx)"),
    ]


def test_syntax_error_has_line_and_column(tmp_path):
    write(tmp_path, {"card.jx": "<div>\n  añó {% if x %}\n</div>"})
    errors, _ = check_all(Catalog(tmp_path))
    assert len(errors) == 1
    assert "Unclosed block" in errors[0].message
    # in characters, not in bytes
    assert (errors[0].line, errors[0].col) == (2, 6)


def test_tags_in_comments_and_raw_blocks_are_not_tags(tmp_path):
    write(tmp_path, {
        "card.jx": "{# <Fake /> #}\n{% raw %}<AlsoFake />{% endraw %}\n<div></div>",
    })
    assert check_all(Catalog(tmp_path)) == ([], 1)


def test_the_error_of_an_imported_component_is_told_once(tmp_path):
    write(tmp_path, {
        "card.jx": "{% if x %}",
        "page.jx": '{#import "card.jx" as Card #}\n<Card />',
        "other.jx": '{#import "card.jx" as Card #}\n<Card />',
    })
    errors, checked = check_all(Catalog(tmp_path))
    assert checked == 3
    assert [e.file for e in errors] == ["card.jx"]


def test_invalid_utf8(tmp_path):
    (tmp_path / "broken.jx").write_bytes(b"<div>\xff\xfe invalid</div>")
    errors, checked = check_all(Catalog(tmp_path))
    assert checked == 1
    assert (errors[0].file, errors[0].line, errors[0].message) == (
        "broken.jx", None, "Not valid UTF-8"
    )


def test_errors_the_compiler_tells_in_other_ways(tmp_path):
    """Without a position, of a file that is not a component, past the end
    of the file, and lines that are not errors."""
    folder = write(tmp_path / "views", {"card.jx": "<div></div>"})
    card = folder.resolve() / "card.jx"
    fake = fake_compiler(
        tmp_path,
        f"{card}: EInOutError: Cannot write",
        f"{card}:99:5: Past the end",
        "/elsewhere/ghost.jx:1:1: Component `Card` is not imported; add it",
        "/elsewhere/ghost.jx:2:1: Cannot find `./x.jx` (looked for /elsewhere/x.jx)",
        "something else",
        "jxc: 0 file(s) written, 1 failed",
    )
    errors, checked = check_all(Catalog(folder, compiler=fake))
    assert checked == 1
    assert [(e.file, e.line, e.col, e.message) for e in errors] == [
        ("/elsewhere/ghost.jx", 1, 0, "Component `Card` is not imported; add it"),
        ("/elsewhere/ghost.jx", 2, 0, "Cannot find `./x.jx` (looked for /elsewhere/x.jx)"),
        ("card.jx", None, None, "EInOutError: Cannot write"),
        ("card.jx", 99, 0, "Past the end"),
    ]
    assert all(e.suggestion is None for e in errors)


# check


def test_check_text(tmp_path, capsys):
    write(tmp_path, {
        "button.jx": BUTTON,
        "card.jx": '{#import "buton.jx" as Button #}\n<Button text="a" />',
    })
    assert check(Catalog(tmp_path)) == 1
    assert capsys.readouterr().out.splitlines() == [
        "✓ button.jx - OK",
        "✗ card.jx:1 - Cannot find `buton.jx` in any of the folders (did you mean 'button.jx'?)",
        "",
        "2 components checked, 1 error",
    ]


def test_check_text_valid(tmp_path, capsys):
    write(tmp_path, {"button.jx": BUTTON})
    assert check(Catalog(tmp_path)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "✓ button.jx - OK",
        "",
        "1 component checked, 0 errors",
    ]


def test_check_text_no_components(tmp_path, capsys):
    assert check(Catalog(tmp_path)) == 1
    assert "No components found" in capsys.readouterr().out


def test_check_text_errors_of_other_files(tmp_path, capsys):
    folder = write(tmp_path / "views", {"card.jx": "<div></div>"})
    fake = fake_compiler(tmp_path, "/elsewhere/ghost.jx:1:1: Boom")
    assert check(Catalog(folder, compiler=fake)) == 1
    assert capsys.readouterr().out.splitlines() == [
        "✓ card.jx - OK",
        "✗ /elsewhere/ghost.jx:1 - Boom",
        "",
        "1 component checked, 1 error",
    ]


def test_check_json(tmp_path, capsys):
    write(tmp_path, {"button.jx": BUTTON})
    assert check(Catalog(tmp_path), format="json") == 0
    assert json.loads(capsys.readouterr().out) == {"checked": 1, "errors": []}

    write(tmp_path, {"card.jx": '{#import "buton.jx" as Button #}\n<Button text="a" />'})
    assert check(Catalog(tmp_path), format="json") == 1
    assert json.loads(capsys.readouterr().out) == {
        "checked": 2,
        "errors": [
            {
                "file": "card.jx",
                "abs_path": str(tmp_path / "card.jx"),
                "line": 1,
                "col": 0,
                "message": "Cannot find `buton.jx` in any of the folders",
                "suggestion": "button.jx",
            }
        ],
    }


def test_check_json_no_components(tmp_path, capsys):
    assert check(Catalog(tmp_path), format="json") == 0
    assert json.loads(capsys.readouterr().out) == {"checked": 0, "errors": []}


# info


def test_catalog_info(tmp_path):
    views = write(tmp_path / "views", {"card.jx": "x", "ui/modal.jx": "x"})
    catalog = Catalog(
        views,
        output=tmp_path / "build",
        autoescape=["html"],
        tags={"shout": lambda *, caller, template: caller()},
    )
    assert catalog_info(catalog) == {
        "folders": [{"path": str(views.resolve())}],
        "output": str((tmp_path / "build").resolve()),
        "autoescape": ["html"],
        "tags": ["shout"],
        "components": ["card.jx", "ui/modal.jx"],
    }


def test_info_text(tmp_path, capsys):
    views = write(tmp_path / "views", {"card.jx": "x"})
    assert info(Catalog(views)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "components: 1",
        "folders:",
        f"  {views.resolve()}",
    ]


def test_info_text_with_output_and_tags(tmp_path, capsys):
    views = write(tmp_path / "views", {"card.jx": "x"})
    catalog = Catalog(
        views,
        output=tmp_path / "build",
        tags={"shout": lambda *, caller, template: caller()},
    )
    assert info(catalog) == 0
    assert capsys.readouterr().out.splitlines() == [
        "components: 1",
        f"output: {(tmp_path / 'build').resolve()}",
        "tags: shout",
        "folders:",
        f"  {views.resolve()}",
    ]


def test_info_text_no_folders(capsys):
    assert info(Catalog()) == 0
    assert capsys.readouterr().out.splitlines() == [
        "components: 0",
        "folders: none registered",
    ]


def test_info_json(tmp_path, capsys):
    views = write(tmp_path / "views", {"card.jx": "x"})
    catalog = Catalog(views)
    assert info(catalog, format="json") == 0
    assert json.loads(capsys.readouterr().out) == catalog_info(catalog)


# parse_source


def test_parse_source():
    source = (
        '{#import "./button.jx" as Button #}\n'
        "<div>\n"
        '  <Button label="Hi" />\n'
        "  <Button>x</Button>\n"
        "</div>\n"
    )
    result = parse_source("page.jx", source)
    assert result["name"] == "page.jx"
    assert result["errors"] == []

    (imp,) = result["imports"]
    assert (imp["name"], imp["path"], imp["start"]) == ("Button", "./button.jx", 0)
    # the offsets are what an editor turns into ranges to click
    assert source[imp["path_start"]:imp["path_end"]] == "./button.jx"
    assert source[imp["name_start"]:imp["name_end"]] == "Button"

    first, second = result["tags"]
    assert (first["name"], first["line"]) == ("Button", 3)
    assert source[first["start"]:first["end"]] == '<Button label="Hi" />'
    # the opening tag, not the whole element
    assert (second["name"], second["line"]) == ("Button", 4)
    assert source[second["start"]:second["end"]] == "<Button>"


def test_parse_source_offsets_count_characters():
    source = '{# añó #}\n{#import "ñ/botón.jx" as Boton #}\n<p>añó</p> <Boton title="ñ" />\n'
    result = parse_source("página.jx", source)
    assert result["errors"] == []
    (imp,) = result["imports"]
    assert source[imp["path_start"]:imp["path_end"]] == "ñ/botón.jx" == imp["path"]
    assert source[imp["name_start"]:imp["name_end"]] == "Boton" == imp["name"]
    assert source[imp["start"]:].startswith("{#import")
    (tag,) = result["tags"]
    assert source[tag["start"]:tag["end"]] == '<Boton title="ñ" />'
    assert (tag["name"], tag["line"]) == ("Boton", 3)


def test_parse_source_error_column_counts_characters():
    # an alias has to be ASCII: the error is at the `ó`, after two `ñ`
    result = parse_source("p.jx", '{#import "ñ/ñ.jx" as Botón #}')
    assert result["imports"] == []
    assert result["errors"] == [
        {"message": "Unexpected text after the import alias", "line": 1, "col": 24}
    ]


def test_parse_source_ignores_raw_and_comments():
    source = "<Real />\n{% raw %}<Fake />{% endraw %}\n{# <AlsoFake /> #}\n"
    assert [t["name"] for t in parse_source("page.jx", source)["tags"]] == ["Real"]


def test_parse_source_broken_body_keeps_the_imports():
    source = '{#import "./a.jx" as A #}\n<div>\n  añó <A>\n</div>\n'
    result = parse_source("broken.jx", source)
    assert [imp["name"] for imp in result["imports"]] == ["A"]
    assert result["tags"] == []
    assert result["errors"] == [{"message": "Unclosed `<A>`", "line": 3, "col": 6}]


def test_parse_source_error_while_reading_the_tokens():
    source = '{#import "./a.jx" as A #}\n{#import nope #}\n<A x={{ 1\n'
    result = parse_source("broken.jx", source)
    # the invalid import is left out; the valid one is kept
    assert [imp["name"] for imp in result["imports"]] == ["A"]
    assert result["tags"] == []
    assert result["errors"] == [{"message": "Unclosed `{{`", "line": 3, "col": 5}]


def test_parse_source_invalid_import_is_the_error():
    result = parse_source("broken.jx", "{#import nope #}\n<div></div>")
    assert result["imports"] == []
    assert result["errors"][0]["line"] == 1
    assert "Expected `{# import" in result["errors"][0]["message"]


def test_parse_source_custom_tags():
    source = '{% cache "key" %}<Card />{% endcache %}'
    result = parse_source("page.jx", source)
    assert result["errors"][0]["message"] == "Unknown statement `{% cache %}`"
    result = parse_source("page.jx", source, tags=["cache"])
    assert result["errors"] == []
    assert [t["name"] for t in result["tags"]] == ["Card"]


def test_parse_source_empty():
    assert parse_source("empty.jx", "") == {
        "name": "empty.jx", "imports": [], "tags": [], "errors": []
    }


def test_parse_source_compiler_refuses():
    with pytest.raises(RuntimeError, match="cannot be a tag"):
        parse_source("page.jx", "<div></div>", tags=["if"])


def test_unknown_filter_with_a_suggestion(tmp_path):
    write(tmp_path, {"card.jx": "{#def items #}\n{{ items | lenght }}"})
    errors, _ = check_all(Catalog(tmp_path))
    assert len(errors) == 1
    assert (errors[0].line, errors[0].col) == (2, 11)
    assert errors[0].message == "No filter named `lenght`"
    assert errors[0].suggestion == "len"


def test_unknown_filter_suggests_a_custom_one(tmp_path):
    write(tmp_path, {"card.jx": "{{ 1 | prise }}"})
    errors, _ = check_all(Catalog(tmp_path, filters={"price": str}))
    assert errors[0].suggestion == "price"


def test_unknown_filter_without_a_suggestion(tmp_path):
    write(tmp_path, {"card.jx": "{{ 1 | xyz123 }}"})
    errors, _ = check_all(Catalog(tmp_path))
    assert errors[0].message == "No filter named `xyz123`"
    assert errors[0].suggestion is None


def test_unknown_import_never_suggests_the_file_itself(tmp_path):
    write(tmp_path, {
        "dialogs/dialog.jx": "d",
        "modal.jx": '{#import "dialog.jx" #}\n<Dialog />',
    })
    errors, _ = check_all(Catalog(tmp_path))
    assert errors[0].file == "modal.jx"
    assert errors[0].suggestion == "dialogs/dialog.jx"


def test_check_all_in_a_folder_with_a_name_that_is_not_ascii(tmp_path):
    folder = tmp_path / "vistas-ñandú"
    write(folder, {"año.jx": "<p>{{ 1 + }}</p>", "sí/card.jx": BUTTON})
    errors, total = check_all(Catalog(folder, compiler=BIN))
    assert total == 2
    assert [(e.file, e.line) for e in errors] == [("año.jx", 1)]
    assert errors[0].abs_path == str(folder.resolve() / "año.jx")
