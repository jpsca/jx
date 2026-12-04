---
name: jx
description: Use this skill for anything Jx — the Python library of server-side components. Covers BOTH (a) library mechanics and integration AND (b) authoring production-ready UI components. Trigger this skill on any mention of Jx, `.jx` files, "components" in a server-rendered Python web app context, or requests to build/create UI components for such an app.
---

# Jx — server-side components for Python

Jx is a Python package that lets you build server-rendered UIs from reusable component files (`.jx`). A `Catalog` finds components in one or more folders and renders them with explicit imports, typed props, an `attrs` pass-through, and a per-component CSS/JS asset system.

Jx compiles each `.jx` file to a Python module. Its syntax looks like Jinja, but **it is not Jinja and doesn't use Jinja2**: see "Not Jinja" below before writing template code from memory.

Requirements: **Linux**, **macOS** or **Windows**, and **Python 3.14+**.

## Mental model

```
Catalog("components/")  ──►  finds .jx files, compiles each one to Python
       │
       ├── catalog.render("page.jx", **kwargs)  ──►  HTML string
       │       └── renders the imported component tree
       │           └── collects assets (CSS/JS) automatically
       │
       └── catalog.add_folder(path)  ──►  more component sources
```

A component file has up to four parts (all optional except the template):

```html+jinja
{#import "./icon.jx" #}              {# imports — the tag is named after the file: <Icon> #}
{#css card.css #}                    {# per-component assets #}
{#js card.js #}
{#def title, subtitle="" #}          {# typed props with defaults #}

<div {{ attrs.render(class="card") }}>
  <Icon name="star" />
  <h3>{{ title }}</h3>
  {{ content }}                      {# main slot #}
</div>
```

## Quick reference

**Install**: `uv add jx` (or `pip install jx`).

**Create a catalog**:

```python
from jx import Catalog
catalog = Catalog("components/", auto_reload=app.debug)
html = catalog.render("page.jx", user=user, title="Home")
```

**Component file**:

- `{#def name, count=0, items: list = [] #}` — required props have no default; types are checked for primitives.
- `{#import "path.jx" #}` — the tag name comes from the file name: `user-card.jx` → `<UserCard>`. Add `as Name` only to choose another name (`{#import "forms/button.jx" as FormButton #}`). Two flavors: absolute (`"button.jx"`, from a catalog folder) and relative (`"./sibling.jx"`). There are **no prefixes** (`@ui/...` is an error).
- `{#css ... #}` / `{#js ... #}` — comma-separated list of files (relative URLs, absolute paths, or full URLs).

**Using a component**: HTML-tag syntax, PascalCase, props with `key="literal"` or `key={{ expr }}`. Booleans support shorthand: `<Input required />` is `required={{ true }}`.

**`attrs`** collects every attribute *not* declared in `{#def}`. Render onto the root element with `{{ attrs.render(class="default") }}` — `class` merges with the caller's; any other attribute passed to `render()` **replaces** the caller's. For a default the caller can override, use `{% do attrs.setdefault(type="button") %}` first.

**Slots** for multiple content areas:

```html+jinja
{% slot header %}default{% endslot %}   {# in component #}
{% fill header %}custom{% endfill %}    {# at call site #}
```

`slot_filled("header")` tells a component whether the caller filled a slot.

**Assets** are collected from the whole tree, deduplicated, in import order. Render with `{{ assets.render() }}` or split via `assets.render_css()` / `assets.render_js(module=True, defer=True)`.

**Validate**: `jx check myapp.setup:catalog` (or `path/to/file.py:catalog`). Catches syntax errors, missing imports, used-but-not-imported tags, missing or mistyped arguments and unknown filters, with "did you mean" suggestions.

## Not Jinja

The syntax is Jinja's, with these differences. Most are compile errors, so run `jx check` after writing components.

- **An unknown name is an error** (`KeyError`), not an empty value. A name must be a prop, a `{% set %}`/`{% for %}` variable, or a catalog global. For a name that may not exist: `{{ x | default("") }}` or `{% if is_defined(x) %}`.
- **No tests**: `x is defined`, `x is odd`, `x is string`... don't exist. `is` is Python's (`x is none`, `x is not none`). Write the condition: `is_defined(x)`, `loop.index % 2 == 1`.
- **Filter names are Python's**: `len` (not `length`/`count`), `str` (not `string`). No `selectattr`/`rejectattr`/`select`/`reject`: use `{% for x in items if x.ok %}`. An unknown filter is a compile error.
- `d` is `default`; `attr` reads `a.b` paths and maps over lists; `map` has no `attribute=`. The full list of filters is in `reference/syntax.md`.
- **Not available**: `{% include %}`, `{% extends %}`, `{% block %}`, `{% call %}`, `{% with %}`, `{% set x %}...{% endset %}`, `namespace()`, `{% break %}`/`{% continue %}`, Jinja extensions, list comprehensions. Use components, slots, `{% set x = ... %}` and loop conditions.
- **A `{% set %}` inside a loop changes the outer variable** (no `namespace()` needed).
- **Python builtins are not names**: no `len(x)`, `str(x)`; only `range()` and `pow()`. Use filters or add the function as a global.
- **Python keywords can't be variable names** (`{% for return in ... %}` is an error).
- Available: `{% if %}`, `{% for %}` (with `else`, `if`, and `loop`), `{% set %}`, `{% do %}`, `{% raw %}`, `{% filter %}`, `{% macro %}`, whitespace control (`{%-`, `-%}`), `~` to join text.

## When to load which reference

The compact summary above is enough for many tasks. Pull a reference file when the user's question is squarely in that area — don't preload them.

| If the user is asking about… | Read |
|---|---|
| **Building a UI component** (button, card, modal, dropdown, form, table, layout, navigation, accordion, toast, etc.) — design choices, accessibility, native-HTML-first, color mode, when to use JS, the authoring checklist | `reference/authoring.md` (always pair with `reference/patterns.md` if the user asks for a specific category we already have a recipe for) |
| **Copy-paste recipes** for buttons, modals (`<dialog>`), dropdowns (Popover API), form inputs, data tables, sidebar layouts, SVG icons | `reference/patterns.md` |
| Catalog options (`filters`, `tags`, `autoescape`, `output`, `pure`, globals), folders, `render` vs `render_string`, compiling for production, `tracer` | `reference/catalog.md` |
| Template syntax in depth: statements, `is` and `is_defined`, names and the scope of `{% set %}`, the list of filters and how they differ from Jinja's, escaping | `reference/syntax.md` |
| Component anatomy in depth, import names, prop types and defaults, slot vs `content` vs prop tradeoffs, naming conventions, the dash-to-underscore rule | `reference/components.md` |
| `attrs.render` / `set` / `setdefault` / `add_class` / `prepend_class` / `remove_class`, class merging rules, forwarding `attrs` to a child component, conditional attributes | `reference/attrs.md` |
| Declaring CSS/JS, asset URL strategies (relative, absolute, build-tool), collection order, deduplication | `reference/assets.md` |
| Wiring Jx into Flask / Django / FastAPI / htmx, passing `request`, CSRF, URL helpers, partial responses for htmx | `reference/frameworks.md` |
| Running `jx check`, `jx info`, `jx parse`, JSON output, programmatic `check_all`, migrating from JinjaX with `jx migrate`, the VSCode extension | `reference/tools.md` |

## Idioms worth remembering

- **Component classes first.** When you call `attrs.render(class="Card")`, the component's own classes are emitted *before* anything the caller passed. Callers extend; they don't replace.
- **`attrs` is for HTML elements, not component tags.** `<Button attrs={{ attrs }} />` is the way to forward a parent's attrs into a child component — `<Button {{ attrs.render() }} />` is a compile error.
- **Underscores in attribute names become dashes** at render time: `data_user_id` → `data-user-id`, `aria_label` → `aria-label`, `hx_get` → `hx-get`. Useful for `data-*`, `aria-*`, htmx, Alpine, etc.
- **Boolean attrs**: `True` renders the attribute name alone (`disabled`); `False` removes it entirely.
- **Auto-reload off in production.** `Catalog(auto_reload=False)` skips the file check on every render; run `catalog.compile()` at deploy.
- **Generated files.** By default each `card.jx` gets a `card.py` written next to it: add `components/**/*.py` to `.gitignore`, or pass `output="build/views"` to the catalog.
- **`dom_id(*parts, random=False)`** is a built-in global — builds an HTML id from strings and objects (`dom_id(post, "edit")` → `post_45_edit`). With `random=True` it ends with a random suffix, for components that need a unique id (popovers, label-for, etc.) without forcing the caller to pass one.
- **Components are fragments.** Don't emit `<!DOCTYPE>` / `<html>` / `<body>` from a leaf component — that belongs to a single `layout.jx`.
