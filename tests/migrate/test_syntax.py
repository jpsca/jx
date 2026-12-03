import pytest

from jx.migrate import migrate_jinja_syntax


@pytest.mark.parametrize(
    "source, expected",
    [
        ("{{ items | length }}", "{{ items | len }}"),
        ("{{ items|length }}", "{{ items|len }}"),
        ("{{ items | count }}", "{{ items | len }}"),
        ("{{ value | string }}", "{{ value | str }}"),
        ("{% if items | length > 2 %}", "{% if items | len > 2 %}"),
        ("{% if title is defined %}", "{% if is_defined(title) %}"),
        ("{% if user.name is defined %}", "{% if is_defined(user.name) %}"),
        ('{% if data["key"] is defined %}', '{% if is_defined(data["key"]) %}'),
        ("{% if title is not defined %}", "{% if not is_defined(title) %}"),
        ("{% if title is undefined %}", "{% if not is_defined(title) %}"),
        ("{{ a if b is defined else c | length }}", "{{ a if is_defined(b) else c | len }}"),
    ],
)
def test_rewrites(source, expected):
    assert migrate_jinja_syntax(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        # outside of the code
        "<p>The length | length is defined</p>",
        "{# items | length #}",
        # inside of a string
        '{{ "a | length" }}',
        "{{ 'x is defined' }}",
        '{{ "it\\"s | string" | upper }}',
        # other names
        "{{ items | lengths }}",
        "{{ counter | counted }}",
        "{% if x is none %}",
        # a raw block
        "{% raw %}{{ items | length }}{% endraw %}",
    ],
)
def test_leaves_alone(source):
    assert migrate_jinja_syntax(source) == source


def test_string_and_code_in_the_same_expression():
    source = """{{ items | join(" | length ") | length }}"""
    assert migrate_jinja_syntax(source) == """{{ items | join(" | length ") | len }}"""
