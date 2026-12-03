---
title: Catalog
description: Configuring and using the Jx Catalog
---

The `Catalog` finds your components and renders them. Most projects create one when the app starts and use it everywhere.

```python
from jx import Catalog

catalog = Catalog("components/")
```

## Folders

The catalog looks for components in the folders you give it. The first argument is a shortcut for the most common case, a single folder:

```python
# These are equivalent:
catalog = Catalog("components/")

catalog = Catalog()
catalog.add_folder("components/")
```

You can add as many folders as you need:

```python
catalog = Catalog()
catalog.add_folder("components/")
catalog.add_folder("layouts/")
```

A component is known by its path inside its folder, both to render it and to import it:

```python
catalog.render("forms/input.jx")
```

```html+jinja
{#import "forms/input.jx" #}
```

If two folders have a component with the same path, the one of the folder added first is used.

## Rendering

### `render(relpath, globals=None, **kwargs)`

Renders a component and returns its HTML:

```python
html = catalog.render("user-profile.jx", user=user, posts=posts)
```

- `relpath` is the path of the component. You can leave out the `.jx`.
- `**kwargs` are the arguments of the component.
- `globals` are extra variables for this render only, available in the component and in every component it uses:

```python
html = catalog.render(
    "page.jx",
    globals={"request": request, "csrf_token": token},
    title="Dashboard",
)
```

### `render_string(source, globals=None, **kwargs)`

Renders a component written in a string instead of a file:

```python
html = catalog.render_string(
    "{#def name #}<h1>Hello, {{ name }}!</h1>",
    name="World",
)
# <h1>Hello, World!</h1>
```

It is useful for tests and small snippets. The string can import components of the catalog by their path, but not with a relative path (`./card.jx`), because it has no folder.

:::note
Each different string is compiled the first time it is rendered, which takes a few milliseconds. Don't use it for text that is different on every call.
:::

## Globals

Globals are variables that every component can use without receiving them as arguments. Pass them when you create the catalog:

```python
catalog = Catalog(
    "components/",
    site_name="My App",
    url_for=url_for,
)
```

```html+jinja {title="components/footer.jx"}
<footer>
  <a href="{{ url_for('home') }}">{{ site_name }}</a>
</footer>
```

You can also add or change them later, in `catalog.globals`:

```python
catalog.globals["current_year"] = 2026
```

For values that change with each request, like the current user, use the `globals` argument of [`render()`](#rendering).

:::warning
Using a name that is not an argument or a global is an error. It is not an empty value, as in Jinja.
:::

Jx adds one global of its own:

### `dom_id(*parts, random=False)`

Makes the `id` of an HTML element from texts and objects, joined with underscores:

```html+jinja {title="components/post.jx"}
{#def post #}

<article id="{{ dom_id(post) }}">
  <h2>{{ post.title }}</h2>
  <a href="#{{ dom_id(post, 'comments') }}">Comments</a>
</article>
```

```html
<article id="post_45">
  <h2>Hello</h2>
  <a href="#post_45_comments">Comments</a>
</article>
```

Each part of the id depends on what you give it:

| Part | Result |
|---|---|
| A text or a whole number | The same value: `dom_id("row", 3)` is `row_3` |
| An object | The name of its class and its key: `post_45` |
| An object without a key | `new_` and the name of its class: `new_post` |
| A class | Its name: `dom_id(Post)` is `post` |

The key of an object is its `pk` or its `id`. To use another value, give your class a `to_key()` method that returns it.

The same arguments always give the same id, so other code can find the element: a `<label>`, a script, or a test.

With `random=True`, the id ends with a random text, different each time. Use it when an element needs an id but nobody else has to know it:

```html+jinja {title="components/input.jx"}
{#def name, label="", id="" #}

{% set input_id = id or dom_id("input", name, random=True) %}

{% if label %}
  <label for="{{ input_id }}">{{ label }}</label>
{% endif %}
<input id="{{ input_id }}" name="{{ name }}" {{ attrs.render() }} />
```

```html
<label for="input_email_3f2a9c1b04d7">Email</label>
<input id="input_email_3f2a9c1b04d7" name="email" />
```

:::note
A random id changes every time the component is rendered. Don't use it for an element that other code has to find later.
:::

You can also use it in Python: `from jx import dom_id`.

## Filters

A filter is a function that changes a value in a component. Add your own with the `filters` option:

```python
def format_price(value, currency="$"):
    return f"{currency}{value:,.2f}"

catalog = Catalog(
    "components/",
    filters={"price": format_price},
)
```

```html+jinja
<span>{{ product.price | price }}</span>
<span>{{ product.price | price("€") }}</span>
```

The value before the `|` is the first argument of the function.

To add filters after creating the catalog, use `catalog.add_filters({...})`.

## Escaping

Jx escapes the values your components render, so text that comes from your users can't add HTML to your pages:

```html+jinja
{#def comment #}
<p>{{ comment }}</p>
```

```python
catalog.render("comment.jx", comment="<script>alert(1)</script>")
# <p>&lt;script&gt;alert(1)&lt;/script&gt;</p>
```

What a component renders, and what `attrs.render()` returns, is already HTML and is not escaped again. For a value of your own that is HTML you trust, use the `safe` filter: `{{ article.body_html | safe }}`.

Escaping depends on the name of the file. It is on for `.jx`, `.html.jx` and `.xml.jx` files, and off for any other, like `.txt.jx` or `.json.jx`, where there is no HTML to protect.

You can change this with the `autoescape` option:

```python
# Only escape in these
catalog = Catalog("components/", autoescape=["html", "xml"])

# Never escape
catalog = Catalog("components/", autoescape=False)
```

## Custom tags

You can add your own block tags, to do something with a part of a component. For example, a tag to render a fragment only once and reuse the result:

```python
fragments = {}

def cache(key, *, caller, template):
    if key not in fragments:
        fragments[key] = caller()
    return fragments[key]

catalog = Catalog("components/", tags={"cache": cache})
```

```html+jinja
{% cache "sidebar" %}
  <Sidebar links={{ links }} />
{% endcache %}
```

The function of a tag receives:

- What is written after the name of the tag, as its arguments: here, `"sidebar"`.
- `caller`: a function that renders what is inside the tag. The content is only rendered if you call it.
- `template`: the path of the component the tag is in.

What the function returns is added to the page as it is, without escaping.

To add tags after creating the catalog, use `catalog.add_tags({...})`.

## Calling a function only once

Some globals always return the same result for the same arguments, like a `url_for` that builds the URL of a route. List their names in `pure`, and Jx will call them once and remember the result, instead of calling them on every render:

```python
catalog = Catalog(
    "components/",
    auto_reload=False,
    pure=["url_for"],
    url_for=url_for,
)
```

```html+jinja
<a href="{{ url_for('home') }}">Home</a>
<a href="{{ url_for('post', id=post.id) }}">{{ post.title }}</a>
```

A result is remembered for each different set of arguments, when they are text, whole numbers or `None`. A call with anything else is made every time.

:::note
With `auto_reload` on, nothing is remembered, so this only makes a difference in production.
:::

:::warning
Only list functions whose result doesn't depend on the request or the user. A function that reads the current user must not be in `pure`.
:::

## Seeing what is rendered

`catalog.tracer` is a function that every component is rendered through. It is made for development tools: to measure how long each component takes, or to show which ones a page is made of.

```python
import time

def tracer(relpath, render, kwargs):
    start = time.perf_counter()
    try:
        return render(**kwargs)
    finally:
        print(relpath, time.perf_counter() - start)

catalog.tracer = tracer
```

It receives the path of the component, the function that renders it and its arguments, and must return what `render(**kwargs)` returns.

Set it to `None`, its default, to stop. Without a tracer, rendering is not slowed down at all.

## Other options

These options control how components are compiled. They are explained in [Compiling components](/docs/compiling/).

| Option | Default | What it does |
|---|---|---|
| `auto_reload` | `True` | Check before each render if the components changed. Turn it off in production. |
| `output` | `None` | A folder for the generated Python files, instead of next to each component. |
| `compiler` | `None` | `False` to never compile: every component must be compiled ahead. |

## Other methods

### `compile()`

Compiles every component of the catalog. See [Compiling components](/docs/compiling/#in-production).

### `has_component(relpath)`

Returns `True` if the catalog has a component with that path:

```python
if catalog.has_component("emails/welcome.txt.jx"):
    ...
```

## With your web framework

The catalog only needs the things your components use, like `url_for`, as globals:

```python {title="Flask"}
from flask import Flask, url_for
from jx import Catalog

app = Flask(__name__)
catalog = Catalog(
    "components/",
    auto_reload=app.debug,
    url_for=url_for,
)

@app.route("/")
def home():
    return catalog.render("pages/home.jx", products=get_products())
```

There is a guide for each of [Flask](/docs/working/flask/), [Django](/docs/working/django/) and [FastAPI](/docs/working/fastapi/).
