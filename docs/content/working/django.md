---
title: Working with Django
description: Integrating Jx components with Django applications
---

[Django](https://www.djangoproject.com/){target=_blank} is a full-featured Python web framework. Jx doesn't use Django's template engine, nor Jinja2: you create a catalog, and render your components from your views. Django's templates keep working for the admin and for the apps that use them.

## Basic Setup

### Step 1: Create the Catalog

Create a module with the catalog. Give it the Django utilities your components will use, as globals:

```python {title="myproject/components.py"}
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from jx import Catalog

catalog = Catalog(
    settings.BASE_DIR / "components",
    auto_reload=settings.DEBUG,
    static=static,
    url=reverse,
)
```

### Step 2: Use It in Your Views

```python {title="views.py"}
from django.http import HttpResponse
from myproject.components import catalog


def home(request):
    return HttpResponse(catalog.render("pages/home.jx"))


def product_list(request):
    products = Product.objects.all()
    return HttpResponse(
        catalog.render("pages/products.jx", products=products)
    )
```

```html+jinja {title="components/pages/home.jx"}
<a href="{{ url('product_list') }}">Products</a>
<img src="{{ static('img/logo.png') }}" alt="Logo">
```

## Adding Django Utilities

### Globals

Add to the catalog any other utility your components need:

```python {title="myproject/components.py"}
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.timezone import now
from jx import Catalog

catalog = Catalog(
    settings.BASE_DIR / "components",
    auto_reload=settings.DEBUG,

    # URL helpers
    static=static,
    url=reverse,

    # Settings access
    settings=settings,
    DEBUG=settings.DEBUG,

    # Utilities
    now=now,
)
```

<Note>
`url` is Django's `reverse`, so the arguments of a URL are passed as `args` or `kwargs`: `{{ url('product', args=[product.pk]) }}`.
</Note>

### Request-Specific Context

For request-specific data like `csrf_token`, `user`, and `messages`, pass them when rendering:

```python {title="views.py"}
from django.middleware.csrf import get_token
from django.contrib import messages as django_messages
from myproject.components import catalog


def render_component(request, component, **kwargs):
    """Helper to render a component with request context."""
    return catalog.render(
        component,
        globals={
            "request": request,
            "user": request.user,
            "csrf_token": get_token(request),
            "messages": django_messages.get_messages(request),
        },
        **kwargs,
    )


def dashboard(request):
    return HttpResponse(
        render_component(request, "pages/dashboard.jx", stats=get_stats())
    )
```

### Creating a Render Shortcut

For convenience, create a response helper similar to Django's `render()`:

```python {title="myproject/shortcuts.py"}
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.contrib import messages as django_messages
from myproject.components import catalog


def render(request, component, context=None, status=200, content_type=None):
    """
    Render a Jx component with Django request context.

    Similar to django.shortcuts.render but for Jx components.
    """
    context = context or {}

    html = catalog.render(
        component,
        globals={
            "request": request,
            "user": request.user,
            "csrf_token": get_token(request),
            "messages": django_messages.get_messages(request),
            "perms": request.user.get_all_permissions() if request.user.is_authenticated else set(),
        },
        **context,
    )

    return HttpResponse(html, status=status, content_type=content_type)
```

```python {title="views.py"}
from myproject.shortcuts import render


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "pages/product.jx", {"product": product})
```

## CSRF Protection

Create a CSRF input component:

```html+jinja {title="components/csrf-input.jx"}
<input type="hidden" name="csrfmiddlewaretoken" value="{{ csrf_token }}">
```

Use it in form components:

```html+jinja {title="components/form.jx"}
{#import "./csrf-input.jx" #}
{#def action, method="post" #}

<form action="{{ action }}" method="{{ method }}" {{ attrs.render() }}>
  {% if method.lower() != "get" %}
    <CsrfInput />
  {% endif %}
  {{ content }}
</form>
```

## Messages Framework

Create a component to display Django messages:

```html+jinja {title="components/messages.jx"}
{#css messages.css #}

{% if messages %}
  <div class="messages">
    {% for message in messages %}
      <div class="message message-{{ message.tags }}">
        {{ message }}
        <button type="button" class="message-close" onclick="this.parentElement.remove()">&times;</button>
      </div>
    {% endfor %}
  </div>
{% endif %}
```

```html+jinja {title="components/layout.jx"}
{#import "./messages.jx" #}
{#def title #}

<!DOCTYPE html>
<html>
<head>
  <title>{{ title }}</title>
  {{ assets.render_css() }}
</head>
<body>
  <Messages />
  <main>
    {{ content }}
  </main>
  {{ assets.render_js() }}
</body>
</html>
```

```python {title="views.py"}
from django.contrib import messages

def save_item(request):
    # ... save logic ...
    messages.success(request, "Item saved successfully!")
    return redirect("item_list")
```

## Authentication

Access user and permissions in components:

```html+jinja {title="components/nav.jx"}
<nav>
  <a href="{{ url('home') }}">Home</a>

  {% if user.is_authenticated %}
    <a href="{{ url('profile') }}">{{ user.username }}</a>

    {% if user.is_staff %}
      <a href="{{ url('admin:index') }}">Admin</a>
    {% endif %}

    <form action="{{ url('logout') }}" method="post" class="inline">
      <input type="hidden" name="csrfmiddlewaretoken" value="{{ csrf_token }}">
      <button type="submit">Logout</button>
    </form>
  {% else %}
    <a href="{{ url('login') }}">Login</a>
    <a href="{{ url('register') }}">Register</a>
  {% endif %}
</nav>
```

### Permission Checks

```html+jinja {title="components/admin-panel.jx"}
{#def user #}

{% if user.is_authenticated and user.has_perm('myapp.change_product') %}
  <div class="admin-panel">
    <h3>Admin Actions</h3>
    <a href="{{ url('admin:myapp_product_changelist') }}">Manage Products</a>
  </div>
{% endif %}
```

## Static Files

### Using Django's Static Helper

The `static` function is one of the globals of the catalog:

```html+jinja {title="components/layout.jx"}
{#def title #}

<!DOCTYPE html>
<html>
<head>
  <title>{{ title }}</title>
  <link rel="icon" href="{{ static('favicon.ico') }}">
  {{ assets.render_css() }}
</head>
<body>
  {{ content }}
  {{ assets.render_js() }}
</body>
</html>
```

### Component Assets

For component CSS and JS, use paths relative to your static folder:

```html+jinja {title="components/card.jx"}
{#css css/components/card.css #}
{#def title #}

<div {{ attrs.render(class="card") }}>
  <h3>{{ title }}</h3>
  {{ content }}
</div>
```

Then render them using the `static` helper:

```html+jinja {title="components/layout.jx"}
<head>
  {% for css_file in assets.collect_css() %}
    <link rel="stylesheet" href="{{ static(css_file) }}">
  {% endfor %}
</head>
<body>
  {{ content }}
  {% for js_file in assets.collect_js() %}
    <script type="module" src="{{ static(js_file) }}"></script>
  {% endfor %}
</body>
```

## Class-Based Views

Create a mixin for class-based views:

```python {title="myproject/mixins.py"}
from django.views import View
from myproject.shortcuts import render


class JxMixin:
    """Mixin for class-based views to render Jx components."""

    component_name = None

    def render_component(self, context=None, **kwargs):
        """Render the component with the given context."""
        return render(self.request, self.component_name, context, **kwargs)


class JxTemplateView(JxMixin, View):
    """A view that renders a Jx component."""

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        return self.render_component(context)

    def get_context_data(self, **kwargs):
        return kwargs
```

```python {title="views.py"}
from django.views import View
from myproject.mixins import JxMixin, JxTemplateView


class HomeView(JxTemplateView):
    component_name = "pages/home.jx"


class ProductListView(JxMixin, View):
    component_name = "pages/products.jx"

    def get(self, request):
        products = Product.objects.all()
        return self.render_component({"products": products})
```

```python {title="urls.py"}
from django.urls import path
from . import views

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("products/", views.ProductListView.as_view(), name="products"),
]
```

## Multi-App Setup

Each Django app can keep its components in its own folder. Add each folder to the catalog:

```python {title="myproject/components.py"}
catalog = Catalog(
    auto_reload=settings.DEBUG,
    static=static,
    url=reverse,
)

# Shared components
catalog.add_folder(settings.BASE_DIR / "components")

# Components of each app
catalog.add_folder(settings.BASE_DIR / "blog" / "components")
catalog.add_folder(settings.BASE_DIR / "shop" / "components")
```

All the folders share the same paths, so put the components of each app in a subfolder with its name, as Django does with the templates of an app:

```
blog/
  components/
    blog/
      post-card.jx        → "blog/post-card.jx"
shop/
  components/
    shop/
      product-card.jx     → "shop/product-card.jx"
```

```html+jinja {title="usage"}
{#import "layout.jx" #}
{#import "blog/post-card.jx" #}
{#import "shop/product-card.jx" #}

<Layout title="Home">
  <section>
    <h2>Latest Posts</h2>
    {% for post in posts %}
      <PostCard post={{ post }} />
    {% endfor %}
  </section>

  <section>
    <h2>Featured Products</h2>
    {% for product in products %}
      <ProductCard product={{ product }} />
    {% endfor %}
  </section>
</Layout>
```

## Error Pages

Create custom error handlers:

```python {title="myproject/views.py"}
from django.http import HttpResponse
from myproject.components import catalog
from myproject.shortcuts import render


def handler404(request, exception):
    return render(request, "errors/404.jx", status=404)


def handler500(request):
    return HttpResponse(catalog.render("errors/500.jx"), status=500)
```

<Warning>
The 500 page is rendered after something failed, maybe the database. Don't use in it a layout that needs `user` or `messages`: write it as a component that needs nothing.
</Warning>

```python {title="urls.py"}
handler404 = "myproject.views.handler404"
handler500 = "myproject.views.handler500"
```

```html+jinja {title="components/errors/404.jx"}
{#import "../layout.jx" #}

<Layout title="Page Not Found">
  <div class="error-page">
    <h1>404</h1>
    <p>The page you're looking for doesn't exist.</p>
    <a href="{{ url('home') }}" class="btn">Go Home</a>
  </div>
</Layout>
```

## Complete Example

Here's a complete setup:

```python {title="myproject/components.py"}
from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from jx import Catalog

catalog = Catalog(
    settings.BASE_DIR / "components",
    auto_reload=settings.DEBUG,
    static=static,
    url=reverse,
    DEBUG=settings.DEBUG,
)
```

```python {title="myproject/shortcuts.py"}
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.contrib import messages as django_messages
from .components import catalog


def render(request, component, context=None, status=200):
    context = context or {}
    html = catalog.render(
        component,
        globals={
            "request": request,
            "user": request.user,
            "csrf_token": get_token(request),
            "messages": django_messages.get_messages(request),
        },
        **context,
    )
    return HttpResponse(html, status=status)
```

```python {title="views.py"}
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from myproject.shortcuts import render
from .models import Product


def product_list(request):
    products = Product.objects.all()
    return render(request, "pages/products.jx", {"products": products})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "pages/product.jx", {"product": product})


def product_create(request):
    if request.method == "POST":
        # ... create logic ...
        messages.success(request, "Product created!")
        return redirect("product_list")
    return render(request, "pages/product-form.jx")
```

## Production Settings

In production, `auto_reload` is off because `DEBUG` is `False`. Compile the components before the app starts handling requests, for example in the `ready()` of an app:

```python {title="myproject/apps.py"}
from django.apps import AppConfig
from django.conf import settings


class MyProjectConfig(AppConfig):
    name = "myproject"

    def ready(self):
        from .components import catalog

        if not settings.DEBUG:
            catalog.compile()
```

See [Compiling components](/docs/compiling/) for what this does, and for the generated files to add to your `.gitignore`.
