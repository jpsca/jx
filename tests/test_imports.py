"""
`{# import "path.jx" #}`: without `as`, a component is named after its file.
"""

import pytest

from jx import Catalog
from jx.errors import CompileError
from jx.tools import parse_source, relpath_to_tag


def write(folder, files):
    for name, source in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return folder


# The file of a component and the name it is imported with
NAMES = [
    ("card.jx", "Card"),
    ("user-card.jx", "UserCard"),
    ("form_input.jx", "FormInput"),
    ("path/to/user-card.jx", "UserCard"),
    ("./form_input.jx", "FormInput"),
    ("../ui/close-btn.jx", "CloseBtn"),
    # any number of `-` and `_` together count as one
    ("form__input.jx", "FormInput"),
    ("form-_--input.jx", "FormInput"),
    ("_partial.jx", "Partial"),
    ("card-.jx", "Card"),
    # what is before the first dot
    ("sitemap.xml.jx", "Sitemap"),
    ("mail.txt.jx", "Mail"),
    # only the first letter of each part changes
    ("userCard.jx", "UserCard"),
    ("HTMLBlock.jx", "HTMLBlock"),
    ("html-block.jx", "HtmlBlock"),
    ("step-2.jx", "Step2"),
    ("h1.jx", "H1"),
    # no valid name
    ("404.jx", ""),
    ("2-columns.jx", ""),
    ("_.jx", ""),
    ("botón.jx", ""),
    ("my card.jx", ""),
    ("price$.jx", ""),
]


@pytest.mark.parametrize("path, name", NAMES)
def test_the_name_a_file_gives(path, name):
    """The compiler and the tools agree."""
    assert relpath_to_tag(path) == name
    result = parse_source("page.jx", f'{{#import "{path}" #}}')
    if name:
        assert result["errors"] == []
        assert [imp["name"] for imp in result["imports"]] == [name]
    else:
        assert result["imports"] == []
        assert result["errors"][0]["message"] == (
            f"Cannot make a name for the component from `{path}`: "
            f'give it one with `{{# import "{path}" as Name #}}`'
        )


def test_import_without_a_name(tmp_path):
    write(tmp_path, {
        "path/user-card.jx": "{#def name #}<b>{{ name }}</b>",
        "ui/form_input.jx": "<input {{ attrs.render() }}>",
        "ui/form.jx": (
            '{#import "path/user-card.jx" #}\n'
            '{#import "./form_input.jx" #}\n'
            '<UserCard name="Ana"></UserCard><FormInput type="text" />'
        ),
    })
    assert Catalog(tmp_path).render("ui/form.jx") == '<b>Ana</b><input type="text">'


def test_both_ways_of_importing_together(tmp_path):
    write(tmp_path, {
        "layouts/app.jx": "<main>{{ content }}</main>",
        "user-card.jx": "<b>card</b>",
        "page.jx": (
            '{#- import "layouts/app.jx" as Layout -#}\n'
            "{#import 'user-card.jx'#}\n"
            "<Layout><UserCard /></Layout>"
        ),
    })
    assert Catalog(tmp_path).render("page.jx") == "<main><b>card</b></main>"


def test_the_same_module_with_and_without_a_name(tmp_path):
    """The name is only how the file is written: what is compiled is the same."""
    write(tmp_path / "short", {"card.jx": "<b>x</b>", "page.jx": '{#import "card.jx" #}\n<Card />'})
    write(tmp_path / "long", {"card.jx": "<b>x</b>", "page.jx": '{#import "card.jx" as Card #}\n<Card />'})
    Catalog(tmp_path / "short").compile()
    Catalog(tmp_path / "long").compile()
    short = (tmp_path / "short" / "page.py").read_text()
    long = (tmp_path / "long" / "page.py").read_text()

    def code(module):
        # without the map of the lines to the template, which has its length
        return [line for line in module.splitlines() if not line.startswith("LINEMAP")]

    assert code(short) == code(long)


def test_a_file_that_gives_no_name_needs_one(tmp_path):
    write(tmp_path, {"404.jx": "not found", "page.jx": '\n  {#import "404.jx" #}\n<p></p>'})
    with pytest.raises(CompileError) as err:
        Catalog(tmp_path).compile()
    assert "page.jx:2:12: Cannot make a name for the component from `404.jx`" in str(err.value)

    write(tmp_path, {"page.jx": '{#import "404.jx" as NotFound #}\n<NotFound />'})
    assert Catalog(tmp_path).render("page.jx") == "not found"


def test_two_imports_with_the_same_name(tmp_path):
    write(tmp_path, {
        "layouts/app.jx": "L",
        "pages/app.jx": "P",
        "page.jx": '{#import "layouts/app.jx" #}\n{#import "pages/app.jx" #}\n<App />',
    })
    with pytest.raises(CompileError) as err:
        Catalog(tmp_path).compile()
    assert (
        "page.jx:2:1: Two imports are named `App`: give one of them another name with `as`"
        in str(err.value)
    )

    # a name written and one that comes from a file, too
    write(tmp_path, {"page.jx": '{#import "layouts/app.jx" as App #}\n{#import "pages/app.jx" #}'})
    with pytest.raises(CompileError, match="Two imports are named `App`"):
        Catalog(tmp_path).compile()

    write(tmp_path, {
        "page.jx": '{#import "layouts/app.jx" as Layout #}\n{#import "pages/app.jx" #}\n<Layout /><App />',
    })
    assert Catalog(tmp_path).render("page.jx") == "LP"


def test_the_name_is_not_the_one_of_the_file_when_it_has_another(tmp_path):
    write(tmp_path, {
        "card.jx": "c",
        "page.jx": '{#import "card.jx" as Box #}\n<Card />',
    })
    with pytest.raises(CompileError, match="Component `Card` is not imported"):
        Catalog(tmp_path).compile()


@pytest.mark.parametrize("header, said", [
    ('{#import "card.jx" Card #}', "Expected `as` after the import path"),
    ('{#import "card.jx" as #}', "Expected a name after `as`"),
    ('{#import "card.jx" as card #}', "Import alias must start with an uppercase letter"),
    ('{#import "card.jx" as Card Box #}', "Unexpected text after the import alias"),
    ("{#import card.jx #}", 'Expected `{# import "path.jx" #}`'),
    ('{#import "card.jx #}', 'Expected `{# import "path.jx" #}`'),
])
def test_invalid_imports(tmp_path, header, said):
    write(tmp_path, {"card.jx": "c", "page.jx": header})
    with pytest.raises(CompileError) as err:
        Catalog(tmp_path).compile()
    assert said in str(err.value)


def test_parse_source_tells_the_name_and_not_where(tmp_path):
    source = '{#import "ui/user-card.jx" #}\n{#import "card.jx" as Box #}\n<UserCard /><Box />'
    result = parse_source("page.jx", source)
    assert result["errors"] == []
    inferred, written = result["imports"]
    assert (inferred["name"], inferred["path"]) == ("UserCard", "ui/user-card.jx")
    assert source[inferred["path_start"]:inferred["path_end"]] == "ui/user-card.jx"
    # the name is not in the source
    assert (inferred["name_start"], inferred["name_end"]) == (None, None)
    assert written["name"] == "Box"
    assert source[written["name_start"]:written["name_end"]] == "Box"
    assert [tag["name"] for tag in result["tags"]] == ["UserCard", "Box"]
