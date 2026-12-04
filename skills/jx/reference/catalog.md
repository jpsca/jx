# Catalog reference

The `Catalog` is the central manager: it finds components, compiles them, and renders them. One `Catalog` per application is the norm.

## Constructor

```python
from jx import Catalog

catalog = Catalog(
    "components/",              # Optional initial folder (shortcut for add_folder)
    auto_reload=True,           # Re-check the files on each render; turn OFF in production
    filters=None,               # {"name": fn, ...}
    tags=None,                  # custom block tags: {"name": fn, ...}
    autoescape=True,            # True, False, or the extensions to escape: ["html", "xml"]
    output=None,                # folder for the generated Python files
    pure=(),                    # names of globals to call only once per set of arguments
    compiler=None,              # False = never compile at runtime
    **template_globals,         # Any other keyword is a global (site_name=..., url_for=...)
)
```

Everything after the folder is keyword-only.

### Options in detail

- **`folder`**: shortcut for one immediate `add_folder(folder)`. The folder must exist.
- **`auto_reload`**: when `True` (dev default), Jx checks before each render whether a component or anything it imports changed, and compiles it again. Set to `False` in production. A common idiom: `auto_reload=app.debug`.
- **globals**: any keyword that is not an option becomes a global visible to every component. Pass framework helpers here (e.g. `url_for=url_for`). Also `catalog.globals["name"] = value` later. **A misspelled option silently becomes a global** — check the spelling.
- **`filters`**: dict of name → callable, used as `{{ x | name }}` or `{{ x | name(arg) }}`. The value before `|` is the first argument. `catalog.add_filters({...})` adds more later. Because the compiler knows every filter name, an unknown filter is a compile error.
- **`tags`**: custom block tags. `{% cache "sidebar" %}...{% endcache %}` calls `fn("sidebar", caller=..., template="dir/file.jx")`; `caller()` renders the body (only if called). What the function returns is output without escaping. `catalog.add_tags({...})` adds more later.
- **`autoescape`**: escaping depends on the file name — the extension before `.jx`, or `jx` if there is none. `True` escapes `.jx`, `.html.jx` and `.xml.jx`; other files (`.txt.jx`, `.json.jx`) are not escaped. Pass a list of extensions, or `False` to never escape. Use `{{ value | safe }}` for trusted HTML.
- **`output`**: where the generated Python files go. By default each `card.jx` gets a `card.py` next to it (add `components/**/*.py` to `.gitignore`).
- **`pure`**: names of globals whose result only depends on their arguments (e.g. `pure=["url_for"]`). With `auto_reload=False`, calls with text, integer or `None` arguments are made once and remembered. Never list a function that reads the request or the user.
- **`compiler`**: `False` never compiles — rendering a component that wasn't compiled ahead is an error (`ComponentNotCompiledError`).

There is **no** `jinja_env`, `extensions`, `tests`, `file_ext` or `asset_resolver`: Jx doesn't use Jinja2.

## Adding folders

```python
catalog = Catalog()
catalog.add_folder("components/")
catalog.add_folder("layouts/")       # several folders share the same paths
```

Components are imported and rendered by their path relative to their folder:

```html+jinja
{#import "button.jx" #}
{#import "forms/input.jx" #}
```

If two folders have a component with the same path, the folder added first wins. There are **no prefixes**: to keep the components of a library or a blueprint apart, put them in a subfolder (`vendor/ui/button.jx` in a folder `vendor/` is imported as `"ui/button.jx"`).

## Rendering

### `render(relpath, globals=None, **kwargs)`

```python
html = catalog.render("pages/home.jx", user=user, products=products)

html = catalog.render(
    "page.jx",
    globals={"request": request, "csrf_token": token},  # available everywhere in the tree
    title="Dashboard",                                   # only available in page.jx
)
```

- **`relpath`**: path to the component, relative to one of the folders. The `.jx` can be left out.
- **`globals`**: dict of variables for this render only, available to this component and every component it uses. Use this for per-request context (request, current user, CSRF tokens).
- **`**kwargs`**: the props of the root component. Not visible inside children unless re-passed.

It returns `Markup` for a component that is escaped, `str` otherwise. An error while rendering has a traceback that points to the `.jx` file, line and expression.

Because an unknown name is an error, every global a layout uses must be passed on **every** render. Do it in one helper function.

### `render_string(source, globals=None, **kwargs)`

Render a component from a string instead of a file:

```python
source = "{#def name #}\n<h1>Hello, {{ name }}!</h1>"
html = catalog.render_string(source, name="World")
```

Useful for tests and small snippets. Each different string is compiled the first time it is rendered (a few milliseconds), so don't use it for text that differs on every call. The catalog keeps the last `catalog.max_strings` (256) sources compiled. Relative imports (`./sibling.jx`) don't work — there's no folder to resolve from. Absolute imports do.

## Compiling for production

```python
catalog = Catalog("components/", auto_reload=DEBUG)

# deploy step
catalog.compile()
```

`compile()` compiles every component and reports all the errors at once (`CompileError`), with file, line and column. Without it, a component is compiled the first time it is rendered.

A compiled module is checked the first time it is loaded, with or without `auto_reload`, and compiled again if it is missing or out of date.

## Other members

- **`catalog.has_component(relpath)`** → `bool`.
- **`catalog.globals`** — the dict of globals.
- **`catalog.tracer`** — `None`, or a function every component is rendered through. See "Tracing".

To list the components of a catalog, use `jx info --format json` or `jx.tools.catalog_info(catalog)` (see `reference/tools.md`). There is no `list_components`, `get_signature` or `collect_assets`.

## Tracing

`catalog.tracer` is a function that every component is rendered through, or `None` (the default). It is for development tools: timing each component, listing the ones a page is made of.

```python
def tracer(relpath, render, kwargs):
    start = time.perf_counter()
    try:
        return render(**kwargs)
    finally:
        print(relpath, time.perf_counter() - start)

catalog.tracer = tracer
```

- `relpath` — the component's path, e.g. `"layouts/base.jx"`.
- `render` — the function that renders it.
- `kwargs` — what it was called with: the arguments of `catalog.render()`, or the attributes of its tag in another component (dashes as underscores: `data_id`); plus `_globals`, `content` when the tag has content, and `_fills` when it fills slots.

It must return what `render(**kwargs)` returns. The components a component uses are rendered inside its `render(**kwargs)`, so their calls to the tracer are nested in it. The content of a component (`{{ content }}`) is rendered before it, by the component that uses it.

Setting `catalog.tracer` forgets the loaded components: each is loaded again on its next render. Without a tracer, nothing is added to a render.

## Errors

All importable from `jx`: `CompileError` (a mistake in a component, found when compiling), `ComponentNotFoundError`, `ComponentNotCompiledError`, `InvalidPropType` (a value of the wrong type for a typed prop).

## Built-in globals

- **`dom_id(*parts, random=False)`** — returns a string suitable for HTML IDs, made from its parts joined with underscores. A string or an integer is used as is; an object gives its class name and key (`post_45`, or `new_post` without a key; the key is `to_key()` if defined, else the first of `_pk`, `pk`, `id` that is not `None`); a class gives its name. The same arguments always give the same id. With `random=True` a random 12-character suffix is added, e.g. `input_email_3f2a9c1b04d7`: use it for components that need internal IDs (popover targets, `<label for>`, `<input>`) without forcing callers to pass one in. Also importable: `from jx import dom_id`.
- **`is_defined(name)`** — whether a name exists.
- **`slot_filled("name")`** — whether the caller filled a slot.
- **`range()`**, **`pow()`** — the only Python builtins available as names.
- **`assets`**, **`attrs`**, **`content`** — see their references.

```html+jinja
{#def name, label="", id="" #}
{% set input_id = id or dom_id("input", name, random=True) %}
{% if label %}<label for="{{ input_id }}">{{ label }}</label>{% endif %}
<input id="{{ input_id }}" name="{{ name }}" {{ attrs.render() }} />
```

## Production checklist

- `auto_reload=False` (or tied to a debug flag).
- `catalog.compile()` in the deploy step.
- A single `Catalog` instance, created at startup, reused across requests.
- Generated `.py` files ignored in git, or sent elsewhere with `output=`.
