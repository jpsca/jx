# Framework integration

Jx is framework-agnostic — it just renders strings. To wire it into a stack you only need to: (1) create a single `Catalog` at startup, (2) call `render()` from view handlers, (3) give the catalog the framework helpers (`url_for`, CSRF, request, current user) your components use.

Jx has no Jinja environment to share. Components only see the globals you give the catalog, and **using a name that was not given is an error**, not an empty value. So: put what every page needs in one render helper.

## Flask

```python
from flask import Flask, g, get_flashed_messages, request, session, url_for
from jx import Catalog

app = Flask(__name__)
catalog = Catalog(
    "components/",
    auto_reload=app.debug,
    url_for=url_for,
    get_flashed_messages=get_flashed_messages,
    config=app.config,
    request=request,      # Flask's proxies always point to the current request,
    session=session,      # so they are passed once, here
    g=g,
)

@app.route("/")
def home():
    return catalog.render("pages/home.jx", products=get_products())
```

Per-request values of your own go in `globals`:

```python
return catalog.render("pages/dashboard.jx", globals={"current_user": g.user}, stats=stats)
```

### What Flask's templates get that components don't

- **Extension globals** (added to `app.jinja_env.globals`): pass them yourself — `catalog.globals["csrf_token"] = app.jinja_env.globals["csrf_token"]`.
- **Context processors** run inside `render_template()`, not `catalog.render()`. Ask Flask for their values:

  ```python
  def render(relpath, **kwargs):
      context = {}
      app.update_template_context(context)
      return catalog.render(relpath, globals=context, **kwargs)
  ```

- The `before_render_template` / `template_rendered` signals are not sent (Flask-DebugToolbar and `captured_templates` won't see components).

### CSRF (Flask-WTF)

```python
from flask_wtf.csrf import CSRFProtect, generate_csrf

csrf = CSRFProtect(app)
catalog.globals["csrf_token"] = generate_csrf
```

```html+jinja
<form method="post">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
</form>
```

### Blueprints

Use one catalog (`app.catalog = catalog`, then `current_app.catalog.render(...)`). A blueprint can keep its own folder — `catalog.add_folder("blueprints/blog/components/")` — with its components inside a subfolder named as the blueprint (`blog/post-card.jx`), since all folders share the same paths.

### Static URLs

```html+jinja
<img src="{{ url_for('static', filename='logo.png') }}" />

{% for css_file in assets.collect_css() %}
  <link rel="stylesheet" href="{{ url_for('static', filename=css_file) }}">
{% endfor %}
```

## Django

```python
# myproject/components.py
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from jx import Catalog

catalog = Catalog(
    settings.BASE_DIR / "components",
    auto_reload=settings.DEBUG,
    static=static,
    url=reverse,        # {{ url('product', args=[product.pk]) }}
)
```

### A render shortcut

Request-specific values (`request`, `user`, `csrf_token`, `messages`) are passed on each render. Write one shortcut and use it everywhere:

```python
# myproject/shortcuts.py
from django.contrib import messages as django_messages
from django.http import HttpResponse
from django.middleware.csrf import get_token
from myproject.components import catalog

def render(request, component, context=None, status=200, content_type=None):
    html = catalog.render(
        component,
        globals={
            "request": request,
            "user": request.user,
            "csrf_token": get_token(request),
            "messages": django_messages.get_messages(request),
        },
        **(context or {}),
    )
    return HttpResponse(html, status=status, content_type=content_type)
```

```python
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "pages/product.jx", {"product": product})
```

Error handlers (`handler404`, etc.) must use the same shortcut, or the layout fails on a missing global.

### CSRF

```html+jinja
<form method="post">
  <input type="hidden" name="csrfmiddlewaretoken" value="{{ csrf_token }}">
</form>
```

### Class-based views

```python
from django.views.generic import View

class HomeView(View):
    def get(self, request):
        return render(request, "pages/home.jx", {"products": Product.objects.all()})
```

## FastAPI

```python
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from jx import Catalog

app = FastAPI()
catalog = Catalog("components/", auto_reload=DEBUG)


class Templates:
    def __init__(self, request: Request):
        self.request = request

    def render(self, component: str, status_code: int = 200, **context):
        html = catalog.render(
            component,
            globals={"request": self.request, "url_for": self.request.url_for},
            **context,
        )
        return HTMLResponse(html, status_code=status_code)


@app.get("/", name="home")
def home(templates: Templates = Depends()):
    return templates.render("pages/home.jx", products=get_products())
```

- Routes need a `name` for `url_for('home')` to work.
- Exception handlers must pass the same globals as `Templates.render`.
- `catalog.render(...)` is synchronous. In an `async def` route call it directly; if rendering is heavy, `await run_in_threadpool(catalog.render, ...)`.

## htmx

Jx doesn't need anything special for htmx. Two patterns matter:

### 1. htmx attributes via `attrs` (underscore → dash)

```html+jinja title="components/htmx-button.jx"
{#def label, url, target #}

<button {{ attrs.render(
  class="htmx-btn",
  hx_get=url,
  hx_target=target,
  hx_swap="innerHTML",
) }}>
  {{ label }}
</button>
```

`hx_get` becomes `hx-get` automatically. Written directly on an HTML element, use the real name: `<form hx-post="/items">`.

### 2. Partial responses

For htmx requests you usually return only a fragment, not a full page:

```python
@app.route("/products/search")
def search():
    if request.headers.get("HX-Request"):
        return catalog.render("partials/product-list.jx", products=get_products())
    return catalog.render("pages/search.jx", products=get_products())
```

The page imports the same partial (`{#import "../partials/product-list.jx" #}`), so the markup is written once.

Component-declared assets (`{#css ... #}`, `{#js ... #}`) are rendered where `assets.render()` is called — usually the layout — so a fragment doesn't include `<link>`/`<script>` tags. If a fragment uses a component the full page doesn't, import that component in the page too, so its assets are already loaded.

### Common patterns

| Pattern | Sketch |
|---|---|
| Search with debounce | `<input hx-get="/search" hx-trigger="input changed delay:300ms" hx-target="#results">` |
| Infinite scroll | `<div hx-get="/page/2" hx-trigger="revealed" hx-swap="afterend">` |
| Modal dialog over htmx | Server returns a `<dialog>` fragment; htmx swaps it in; client opens with `.showModal()`. |
| Form validation | Server returns the form with errors; htmx swaps in place. Use `hx-swap="outerHTML"`. |
| Out-of-band updates | Return multiple fragments with `hx-swap-oob="true"` on the secondary ones. |

## Cross-cutting tips

- **One Catalog per process.** Don't create it per-request — that defeats caching.
- **Pass the request via `globals`, not as a prop**, so deeply nested components can reach it.
- **Every global a layout uses must be passed on every render**, error pages included.
- **Production**: `auto_reload=False` and `catalog.compile()` at deploy (see `reference/catalog.md`).
- **Don't leak framework specifics into reusable components.** Accept URLs/tokens/users as props or globals.
