---
title: Working with Flask
description: Integrating Jx components with Flask applications
---

[Flask](https://flask.palletsprojects.com/){target=_blank} is a lightweight Python web framework. With Jx you write your pages as components, and keep using Flask's utilities like `url_for`, `flash`, and the session.

## Basic Setup

Create a catalog and use it in your views:

```python {title="app.py"}
from flask import Flask
from jx import Catalog

app = Flask(__name__)
catalog = Catalog(
    "components/",
    auto_reload=app.debug,
)

@app.route("/")
def home():
    return catalog.render("pages/home.jx")
```

## Using Flask's Utilities

Flask's own templates can use `url_for`, `get_flashed_messages`, `config`, `request`, `session` and `g`. Jx components don't use Flask's templates, so they only see what you give the catalog. Pass them as globals:

```python {title="app.py"}
from flask import Flask, g, get_flashed_messages, request, session, url_for
from jx import Catalog

app = Flask(__name__)

catalog = Catalog(
    "components/",
    auto_reload=app.debug,
    url_for=url_for,
    get_flashed_messages=get_flashed_messages,
    config=app.config,
    request=request,
    session=session,
    g=g,
)
```

Now your components can use them:

```html+jinja {title="components/nav.jx"}
<nav>
  <a href="{{ url_for('home') }}">Home</a>
  <a href="{{ url_for('about') }}">About</a>
  {% if session.get('user_id') %}
    <a href="{{ url_for('profile') }}">Profile</a>
    <a href="{{ url_for('logout') }}">Logout</a>
  {% else %}
    <a href="{{ url_for('login') }}">Login</a>
  {% endif %}
</nav>
```

<Note>
You only do this once. `request`, `session` and `g` always point to the request that is being handled, so there is no need to pass them again on each render.
</Note>

A Flask extension that adds a function to Flask's templates, adds it to `app.jinja_env.globals`. To use it in your components, pass it to the catalog too:

```python
catalog.globals["csrf_token"] = app.jinja_env.globals["csrf_token"]
```

Values of your own that change on each request are passed when rendering:

```python {title="views.py"}
@app.route("/dashboard")
def dashboard():
    return catalog.render(
        "pages/dashboard.jx",
        globals={"current_user": g.user},
        stats=get_stats(),
    )
```

## Flash Messages

Create a component to display Flask's flash messages:

```html+jinja {title="components/flash-messages.jx"}
{#css flash-messages.css #}

{% set messages = get_flashed_messages(with_categories=true) %}
{% if messages %}
  <div class="flash-messages">
    {% for category, message in messages %}
      <div class="flash flash-{{ category }}">
        {{ message }}
        <button type="button" class="flash-close" onclick="this.parentElement.remove()">&times;</button>
      </div>
    {% endfor %}
  </div>
{% endif %}
```

```html+jinja {title="components/layout.jx"}
{#import "./flash-messages.jx" #}
{#def title #}

<!DOCTYPE html>
<html>
<head>
  <title>{{ title }}</title>
  {{ assets.render_css() }}
</head>
<body>
  <FlashMessages />
  <main>
    {{ content }}
  </main>
  {{ assets.render_js() }}
</body>
</html>
```

```python {title="views.py"}
from flask import flash, redirect, url_for

@app.route("/save", methods=["POST"])
def save():
    # ... save logic ...
    flash("Changes saved successfully!", "success")
    return redirect(url_for("dashboard"))
```

## CSRF Protection

### With Flask-WTF

If you're using Flask-WTF for CSRF protection, give its `generate_csrf` function to the catalog:

```python {title="app.py"}
from flask_wtf.csrf import CSRFProtect, generate_csrf

csrf = CSRFProtect(app)
catalog.globals["csrf_token"] = generate_csrf
```

And create a component for the token:

```html+jinja {title="components/csrf-input.jx"}
<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
```

Use it in forms:

```html+jinja {title="components/form.jx"}
{#import "./csrf-input.jx" #}
{#def action #}

<form method="post" action="{{ action }}" {{ attrs.render() }}>
  <CsrfInput />
  {{ content }}
</form>
```

```html+jinja {title="usage"}
{#import "form.jx" #}
{#import "input.jx" #}

<Form action={{ url_for('login') }}>
  <Input name="email" type="email" label="Email" required />
  <Input name="password" type="password" label="Password" required />
  <button type="submit">Login</button>
</Form>
```

## Blueprints

Jx works well with Flask blueprints. Use one catalog for the whole app.

### Shared Catalog

```python {title="app.py"}
from flask import Flask, url_for
from jx import Catalog

app = Flask(__name__)
catalog = Catalog("components/", auto_reload=app.debug, url_for=url_for)

# Make the catalog available to the blueprints
app.catalog = catalog
```

```python {title="blueprints/blog.py"}
from flask import Blueprint, current_app

blog = Blueprint("blog", __name__, url_prefix="/blog")

@blog.route("/")
def index():
    posts = get_posts()
    return current_app.catalog.render("blog/index.jx", posts=posts)

@blog.route("/<slug>")
def post(slug):
    post = get_post_by_slug(slug)
    return current_app.catalog.render("blog/post.jx", post=post)
```

### Components of a Blueprint

A blueprint can keep its components in its own folder. Add each folder to the catalog:

```python {title="app.py"}
catalog = Catalog(auto_reload=app.debug, url_for=url_for)

# Shared components
catalog.add_folder("components/")

# Components of each blueprint
catalog.add_folder("blueprints/blog/components/")
catalog.add_folder("blueprints/admin/components/")

app.catalog = catalog
```

All the folders share the same paths, so put the components of each blueprint in a subfolder with its name. That way two blueprints can have a component with the same file name:

```
blueprints/
  blog/
    components/
      blog/
        post-card.jx      → "blog/post-card.jx"
  admin/
    components/
      admin/
        post-card.jx      → "admin/post-card.jx"
```

```html+jinja {title="blueprints/blog/components/blog/post-card.jx"}
{#import "card.jx" #}
{#def post #}

<Card class="post-card">
  <h2><a href="{{ url_for('blog.post', slug=post.slug) }}">{{ post.title }}</a></h2>
  <p>{{ post.excerpt }}</p>
</Card>
```

```html+jinja {title="blueprints/blog/components/blog/index.jx"}
{#import "./post-card.jx" #}
{#def posts #}

{% for post in posts %}
  <PostCard post={{ post }} />
{% endfor %}
```

## Context Processors

Flask runs the `@app.context_processor` functions inside `render_template()`. `catalog.render()` doesn't go through it, so your components don't get those values:

```python {title="app.py"}
@app.context_processor
def inject_globals():
    return {
        "site_name": "My App",
        "current_year": 2026,
    }
```

```html+jinja {title="components/footer.jx"}
<footer>
  <p>&copy; {{ current_year }} {{ site_name }}</p>
</footer>
```

Rendered with `catalog.render("footer.jx")`, this is an error: `current_year` is not defined.

Ask Flask for those values yourself and pass them as globals:

```python
context = {}
app.update_template_context(context)
return catalog.render("pages/home.jx", globals=context)
```

A small helper keeps that out of every view:

```python {title="app.py"}
def render(relpath, **kwargs):
    context = {}
    app.update_template_context(context)
    return catalog.render(relpath, globals=context, **kwargs)


@app.route("/")
def home():
    return render("pages/home.jx", user=g.user)
```

If the values don't change on each request, skip the context processors and give them to the catalog once:

```python {title="app.py"}
catalog = Catalog(
    "components/",
    site_name="My App",
    current_year=2026,
)
```

For the same reason, the `before_render_template` and `template_rendered` signals are not sent for `catalog.render()`. Tools that rely on them, like Flask-DebugToolbar or `captured_templates` in tests, will not see the components rendered this way.

## Static Files

Use Flask's `url_for` for the static files:

```html+jinja {title="components/layout.jx"}
{#def title #}

<!DOCTYPE html>
<html>
<head>
  <title>{{ title }}</title>
  <link rel="icon" href="{{ url_for('static', filename='favicon.ico') }}">
  {{ assets.render_css() }}
</head>
<body>
  {{ content }}
  {{ assets.render_js() }}
</body>
</html>
```

For the assets of a component, you can use absolute paths that match your static folder:

```html+jinja {title="components/card.jx"}
{#css /static/css/card.css #}
{#def title #}

<div {{ attrs.render(class="card") }}>
  <h3>{{ title }}</h3>
  {{ content }}
</div>
```

Or use `url_for` in a loop of your own:

```html+jinja {title="components/layout.jx"}
<head>
  {% for css_file in assets.collect_css() %}
    <link rel="stylesheet" href="{{ url_for('static', filename=css_file) }}">
  {% endfor %}
</head>
```

## Complete Example

Here's a complete Flask application using Jx:

```python {title="app.py"}
from flask import Flask, flash, g, get_flashed_messages, redirect, request, session, url_for
from flask_wtf.csrf import CSRFProtect, generate_csrf
from jx import Catalog

app = Flask(__name__)
app.secret_key = "your-secret-key"
csrf = CSRFProtect(app)

catalog = Catalog(
    "components/",
    auto_reload=app.debug,
    url_for=url_for,
    get_flashed_messages=get_flashed_messages,
    csrf_token=generate_csrf,
    session=session,
)

@app.before_request
def load_user():
    user_id = session.get("user_id")
    g.user = get_user_by_id(user_id) if user_id else None

@app.route("/")
def home():
    return catalog.render("pages/home.jx")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = authenticate(request.form["email"], request.form["password"])
        if user:
            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials", "error")
    return catalog.render("pages/login.jx")

@app.route("/dashboard")
def dashboard():
    if not g.user:
        return redirect(url_for("login"))
    return catalog.render("pages/dashboard.jx", user=g.user)

@app.errorhandler(404)
def not_found(e):
    return catalog.render("errors/404.jx"), 404

if __name__ == "__main__":
    app.run(debug=True)
```

```html+jinja {title="components/layout.jx"}
{#import "./nav.jx" #}
{#import "./flash-messages.jx" #}
{#import "./footer.jx" #}
{#css layout.css #}
{#def title #}

<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} | My App</title>
  {{ assets.render_css() }}
</head>
<body>
  <Nav />
  <FlashMessages />
  <main>
    {{ content }}
  </main>
  <Footer />
  {{ assets.render_js() }}
</body>
</html>
```

```html+jinja {title="components/pages/dashboard.jx"}
{#import "../layout.jx" #}
{#import "../card.jx" #}
{#def user #}

<Layout title="Dashboard">
  <h1>Welcome, {{ user.name }}!</h1>

  <div class="dashboard-grid">
    <Card title="Profile">
      <p>{{ user.email }}</p>
      <a href="{{ url_for('profile') }}">Edit Profile</a>
    </Card>

    <Card title="Settings">
      <a href="{{ url_for('settings') }}">Manage Settings</a>
    </Card>
  </div>
</Layout>
```

## Production Settings

In production, turn off `auto_reload` and compile the components before the app starts handling requests:

```python {title="app.py"}
app = Flask(__name__)

catalog = Catalog(
    "components/",
    auto_reload=app.debug,
    url_for=url_for,
)

if not app.debug:
    catalog.compile()
```

See [Compiling components](/docs/compiling/) for what this does, and for the generated files to add to your `.gitignore`.
