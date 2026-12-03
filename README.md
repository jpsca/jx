<div align="center">
  <h1><img alt="Jx" src="https://raw.githubusercontent.com/jpsca/jx/main/docs/assets/images/logo-jx.png" height="100" align="top"></h1>
</div>
<p align="center">
  <img alt="python: 3.14+" src="https://raw.githubusercontent.com/jpsca/jx/main/docs/python.svg">
  <img alt="license: MIT" src="https://raw.githubusercontent.com/jpsca/jx/main/docs/license.svg">
</p>

### Python server-side components

From chaos to clarity: The power of components in your server-side-rendered Python web app.

Documentation: https://jx.scaletti.dev/

## How It Works

Jx is a Python library for building your pages out of reusable components. A component is a `.jx` file that works like a function: it takes arguments, renders HTML, and can use other components as if they were HTML tags.

Jx compiles each component to Python code, so rendering is fast and most mistakes are found before a page is ever rendered.

### A Component

```jinja
{# import "button.jx" #}
{# def message #}

<div class="greeting">{{ message }}</div>
<Button text="OK" />
```

At the top of the file, a component can have:

- `{# import "path/to/component.jx" #}` - Other components it uses. The name of the tag comes from the name of the file: `button.jx` is `<Button>`.
- `{# def message, count=0 #}` - The arguments it takes, required or with a default value.
- `{# css /static/card.css #}` - The CSS files it needs.
- `{# js /static/card.js #}` - The JavaScript files it needs.

The rest is HTML with a syntax like Jinja's: `{{ value }}`, `{% if %}`, `{% for %}`.

### Rendering It

```python
from jx import Catalog

# Create a catalog with the folder of your components
catalog = Catalog("components/")

# Render a component with its arguments
html = catalog.render("greeting.jx", message="Hello")
```

## Requirements

Jx runs on **Linux** with **Python 3.14** or newer. On macOS or Windows, use it inside a container or WSL.

```bash
uv add jx
# or
pip install jx
```

## Command Line

Jx includes a command to check all your components at once, without rendering them:

```bash
jx check myapp.setup:catalog
```

```
✓ button.jx - OK
✗ page.jx:4 - Component `Buton` is not imported; add `{# import "..." as Buton #}` (did you mean 'Button'?)

2 components checked, 1 error
```

If you are coming from JinjaX, `jx migrate` turns your components into Jx components.

## Visual Studio Code Extension

If you are using Visual Studio Code, install the [Jx Components extension](https://marketplace.visualstudio.com/items?itemName=jpscaletti.jx).

![Jx Components extension](https://raw.githubusercontent.com/jpsca/jx/main/vscode/demo.png)

This extension offers:

- Syntax highlighting of the parts of a component, like `import`, `def`, `css` and `js`, and of the component tags (e.g., `<MyComponent>`)
- Go to the file of a component from its import or from its tag
- Check for mistakes when you save
