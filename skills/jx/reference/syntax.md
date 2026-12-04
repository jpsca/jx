# Template syntax reference

What can be written in the template part of a component: statements, expressions, names, filters and escaping. The syntax is Jinja's, but Jx is not Jinja: this file lists what exists, and where it differs.

## Statements

| Statement | Notes |
|---|---|
| `{{ expr }}` | Output, escaped (see "Escaping"). |
| `{% if %}` / `{% elif %}` / `{% else %}` | |
| `{% for x in items %}` | With `{% else %}`, a condition (`for x in items if x.ok`), `recursive`, and `loop`. |
| `{% set name = value %}` | Only this form: `{% set name %}...{% endset %}` is a compile error. |
| `{% do expr %}` | Evaluates without output: `{% do attrs.set(role="alert") %}`. |
| `{% raw %}` | Text that is not parsed. |
| `{% filter name %}` | Applies a filter to a block. |
| `{% macro name(args) %}` | A function local to the component. |
| `{% slot %}` / `{% fill %}` | See `components.md`. |
| `{% name args %}...{% endname %}` | The block tags of the catalog (`tags=`, see `catalog.md`). |
| `{%- ... -%}` | Whitespace control. |

`loop` has `index`, `index0`, `revindex`, `first`, `last`, `length`, `cycle(...)`, `previtem` and `nextitem`.

**Not available** (compile errors): `{% include %}`, `{% extends %}`, `{% block %}`, `{% with %}`, `{% call %}`, block `{% set %}`, `{% break %}`, `{% continue %}`, `namespace()`, list comprehensions, Jinja's tests, Jinja extensions. Use components, slots, `{% set x = ... %}` and loop conditions.

## Expressions

Expressions are Python's, plus `~` (join as text), filters (`x | name(arg)`) and `.` for both attributes and dict items.

### `is` and `is not`

They are Python's (identity), with the precedence of a comparison: `x is none`, `a is not b`.

- With a number or a string (`x is 3`, `x is "a"`) it is a compile error: use `==`.
- There are no tests: `x is odd` compares `x` with a variable named `odd`. Write the condition: `x % 2 == 1`, `x in items`.

### `is_defined(...)`

Tells whether something exists, without raising if it doesn't:

| Call | True when |
|---|---|
| `is_defined(x)` | The name exists: it is in the globals. Always true for a prop or a `set` variable. |
| `is_defined(obj.attr)` | The attribute exists. |
| `is_defined(obj[key])` | The item exists. |
| `is_defined(any other expression)` | The expression, once evaluated, is not `None`. |

In `is_defined(obj.attr)`, `obj` itself has to exist: if it doesn't, it is the `KeyError` of any other name.

Like `slot_filled`, it is part of the syntax, not a global: it takes one positional argument (anything else is a compile error), and a name the template binds itself (`{% set is_defined = ... %}`, a prop) replaces it.

## Names

A name must be a prop, a `{% set %}` variable, a loop variable or a global. Any other name is a `KeyError` (with a note saying where it was looked for), not an empty value. The two exceptions are `x | default(...)` and `is_defined(x)`.

- **Python builtins are names like the rest.** `range` and `pow` are the only ones that need no global. For the others (`len`, `str`, `isinstance`...) use a filter (`items | len`, `x | str`) or add the function to the globals.
- A prop or a `set` variable named `range` or `pow` replaces the builtin; a global doesn't.
- **Python keywords can't be variable names**: `{% for return in items %}` is a compile error.
- Attributes that the `{#def}` doesn't declare are only in `attrs`, not names.

### Scope of `{% set %}`

There is no loop scope, unlike Jinja:

- A `set` of a name that already exists changes it, also from inside a `for`. A counter needs no `namespace()`.
- A `set` of a new name inside a `for` is not visible after the loop.
- Inside a `{% fill %}`, a macro or the body of a block tag, a `set` never changes the outer value.

```html+jinja
{% set total = 0 %}
{% for item in items %}
  {% set total = total + item.price %}
{% endfor %}
{{ total }}
```

## Filters

`abs`, `attr`, `batch`, `capitalize`, `default` (`d`), `dictsort`, `enumerate`, `escape` (`e`), `first`, `float`, `forceescape`, `groupby`, `indent`, `int`, `join`, `last`, `len`, `list`, `lower`, `map`, `max`, `min`, `random`, `range`, `replace`, `reverse`, `round`, `safe`, `slice`, `sort`, `str`, `striptags`, `sum`, `title`, `tojson`, `trim`, `truncate`, `unique`, `upper`, `urlencode`, `wordcount`, `wordwrap`, `zip`, plus the catalog's own (`filters=`, see `catalog.md`).

A filter that doesn't exist is a compile error (``No filter named `nope` ``). Most work as Jinja's. The differences:

- **Named as in Python**: `x | len` (not `length`, `count`), `x | str` (not `string`).
- **Not in Jinja**: `x | enumerate` (`enumerate(1)` starts at 1), `n | range` (`a | range(b)`), `a | zip(b)`.
- **Jinja's that don't exist**:

  | Jinja | Write |
  |---|---|
  | `items` | `x.items()` |
  | `center` | `x.center(80)` |
  | `format` | `"{}".format(a)` |
  | `select`, `reject`, `selectattr`, `rejectattr` | `{% for x in items if x.ok %}`, or filter before rendering |
  | `filesizeformat`, `xmlattr`, `pprint`, `urlize` | A filter of your own |

- **`attr` does more**: `x | attr("a.b", default="?")` reads an attribute or item of an object or dict, following the dots. With a list, or any other iterable that is not a string or a dict, it returns the list of each one's value: `users | attr("name") | join(", ")`.
- **`map` only applies a filter to each item**, given by name or as a callable the component has (a global, a prop): `x | map("upper")`, `x | map(fn, 2)`. It has no `attribute=`: use `attr`. A name that is not a filter is a `KeyError` at render.

## Escaping

`{{ }}` escapes its value in `.jx`, `.html.jx` and `.xml.jx` files. Other files (`.txt.jx`, `.json.jx`) render values as they are. The catalog's `autoescape` option changes which extensions are escaped (see `catalog.md`).

A value that is already markup is not escaped again: the output of a component, `content`, `attrs.render()`, `assets.render()`, a `markupsafe.Markup`, and `value | safe`. Use `| safe` only for HTML you trust.
