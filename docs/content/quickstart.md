---
title: Quickstart
---

## Requirements

Jx runs on **Linux** with **Python 3.14** or newer. On macOS or Windows, use it inside a container or WSL.

## Install Jx

::: tab | Using "**uv**"

```bash
uv add jx
```

:::

::: tab | Using "**pip**"

```bash
pip install jx
```

:::

## Create a catalog

The catalog is the object that finds and renders your components. Point it to the folder where they will live:

```python {title="app.py"}
from jx import Catalog

catalog = Catalog("components/")
```

## Create a component

A component is a `.jx` file. Create `card.jx` inside your components folder:

```html+jinja {title="components/card.jx"}
{#def title, url #}

<div class="card">
  <h2>{{ title }}</h2>
  <p>{{ content }}</p>
  <a href="{{ url }}">Read more</a>
</div>
```

The first line declares the arguments the component takes. `content` is whatever is written between its tags.

## Use the component

Import the component in another one and use it like an HTML tag:

```html+jinja {title="components/dashboard.jx"}
{#import "card.jx" #}

<Card title="Trees" url="/trees">
  We have the best trees
</Card>

<Card title="Spades" url="/spades">
  The best spades in the land
</Card>
```

The component is named after its file: `card.jx` is `<Card>`, and `user-card.jx` would be `<UserCard>`.

## Render it

```python {title="views.py"}
from .app import catalog

def dashboard_view():
    return catalog.render("dashboard.jx")
```

```html
<div class="card">
  <h2>Trees</h2>
  <p>We have the best trees</p>
  <a href="/trees">Read more</a>
</div>

<div class="card">
  <h2>Spades</h2>
  <p>The best spades in the land</p>
  <a href="/spades">Read more</a>
</div>
```

:::note | Where did those `.py` files come from?
After the first render, you will find a `card.py` and a `dashboard.py` next to your components. Jx turns each component into Python code to render it fast. You never edit those files. [Compiling components](/docs/compiling/) explains what to do with them.
:::
