from jx.migrate import (
    kebab_case,
    protect_blocks,
    restore_blocks,
    to_pascal_case,
)


class TestToPascalCase:
    def test_simple(self):
        assert to_pascal_case("button") == "Button"

    def test_kebab(self):
        assert to_pascal_case("my-button") == "MyButton"

    def test_snake(self):
        assert to_pascal_case("my_button") == "MyButton"

    def test_already_pascal(self):
        assert to_pascal_case("Button") == "Button"

    def test_mixed_separators(self):
        assert to_pascal_case("my-cool_widget") == "MyCoolWidget"

    def test_single_char(self):
        assert to_pascal_case("a") == "A"


class TestKebabCase:
    def test_simple(self):
        assert kebab_case("Button") == "button"

    def test_multi_word(self):
        assert kebab_case("MyButton") == "my-button"

    def test_already_lower(self):
        assert kebab_case("button") == "button"


class TestBlockProtection:
    def test_protect_and_restore(self):
        source = "before {% raw %}<Card />{% endraw %} after"
        protected, placeholders = protect_blocks(source)
        assert "<Card />" not in protected
        assert len(placeholders) == 1
        restored = restore_blocks(protected, placeholders)
        assert restored == source

    def test_multiple_raw_blocks(self):
        source = "{% raw %}A{% endraw %} middle {% raw %}B{% endraw %}"
        protected, placeholders = protect_blocks(source)
        assert len(placeholders) == 2
        restored = restore_blocks(protected, placeholders)
        assert restored == source

    def test_no_raw_blocks(self):
        source = "<Card />"
        protected, placeholders = protect_blocks(source)
        assert protected == source
        assert len(placeholders) == 0

    def test_whitespace_variants(self):
        source = "{%- raw -%}<Card />{%- endraw -%}"
        protected, placeholders = protect_blocks(source)
        assert "<Card />" not in protected
        restored = restore_blocks(protected, placeholders)
        assert restored == source

    def test_comments_but_not_declarations(self):
        source = '{#def a #}{#- css a.css #}{#import "b.jx" #}{# <Card> #}'
        protected, placeholders = protect_blocks(source)
        assert protected.startswith('{#def a #}{#- css a.css #}{#import "b.jx" #}')
        assert list(placeholders.values()) == ["{# <Card> #}"]
        assert restore_blocks(protected, placeholders) == source

    def test_comment_opener_in_a_string(self):
        source = '{{ "{#" }}<Card />{# end #}'
        protected, placeholders = protect_blocks(source)
        assert protected.startswith('{{ "{#" }}<Card />')
        assert list(placeholders.values()) == ["{# end #}"]
