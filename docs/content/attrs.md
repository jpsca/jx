---
title: Attrs
description: Handling extra HTML attributes
---

The `attrs` object is one of Jx's most useful features. It collects any HTML attributes you pass to a component that aren't declared in its `{#def}` statement.

## The Problem Attrs Solves

Imagine a button component:

```html+jinja
{#def text #}

<button class="btn">{{ text }}</button>
```

This works, but what if you need to add an `id`, `disabled`, or `data-*` attribute? Do you add them all to `{#def}`? That's impractical.

Instead, use `attrs`:

```html+jinja
{#def text #}

<button {{ attrs.render(class="btn") }}>
  {{ text }}
</button>
```

Now any extra attributes are automatically collected and rendered:

```html+jinja
<Button text="Save" id="save-btn" disabled data-action="save" />
```

**Renders as:**

```html
<button class="btn" data-action="save" id="save-btn" disabled>Save</button>
```

The attributes are rendered in alphabetical order, with the ones without a value, like `disabled`, at the end.

## How It Works

When you pass attributes to a component:

1. **Declared arguments** (from `{#def}`) are extracted and available as variables
2. **Everything else** goes into the `attrs` object
3. You call `attrs.render()` to output them as HTML attributes

```html+jinja
{#def title #}  {# 'title' is a declared argument #}

<div {{ attrs.render() }}>  {# Everything else becomes attrs #}
  <h2>{{ title }}</h2>
  {{ content }}
</div>
```

```html+jinja
<Card title="Hello" class="card-primary" id="main-card" data-index="1" />
```

Here:
- `title="Hello"` → Available as `{{ title }}`
- `class="..."`, `id="..."`, `data-index="..."` → Go into `attrs`

## Basic Usage

### Rendering All Attrs

The simplest use case:

```html+jinja
<div {{ attrs.render() }}>
  ...
</div>
```

This outputs all extra attributes as HTML.

### Adding Attributes

You can give `attrs.render()` more attributes to render:

```html+jinja
<button {{ attrs.render(class="btn", data_role="action") }}>
  {{ content }}
</button>
```

These are added to the ones the component received. If the component received an attribute with the same name, the value you give here replaces it. The exception is `class`, which is merged, as explained next.

<Tip>
For a value that whoever uses the component can change, like the `type` of a button, use [`attrs.setdefault()`](#attrssetdefaultkwargs) instead.
</Tip>

### Class Merging

The `class` attribute is special; it merges instead of replacing:

```html+jinja
{#def text #}

<button {{ attrs.render(class="btn") }}>
  {{ text }}
</button>
```

```html+jinja
<Button text="Save" class="btn-primary" />
```

**Renders as:**

```html
<button class="btn btn-primary">Save</button>
```

Both classes are included!

## Attrs Methods

The `attrs` object has several useful methods:

### `attrs.render(**kwargs)`

Renders all attributes as an HTML string.

You can pass additional attributes to merge:

```html+jinja
<div {{ attrs.render(class="card", role="region") }}>
  ...
</div>
```

**Merging rules:**

- `class`: The classes are merged. The ones you give here go first, then the ones the component received
- Other attributes: The value you give here replaces the one the component received
- `True`: Renders as a boolean attribute (e.g., `disabled`)
- `False`: Removes the attribute
- Underscores become dashes: `data_id` → `data-id`

### `attrs.set(**kwargs)`

Modifies attributes before rendering:

```html+jinja
{#def title, highlighted=false #}

{% if highlighted %}
  {% do attrs.set(class="card card-highlighted", role="alert") %}
{% endif %}

<div {{ attrs.render(class="card") }}>
  <h3>{{ title }}</h3>
  {{ content }}
</div>
```

**Options:**

- `attrs.set(id="new-id")` - Set an attribute
- `attrs.set(disabled=True)` - Add a boolean attribute
- `attrs.set(class="extra-class")` - Add to existing classes
- `attrs.set(data_foo="bar")` - Underscores become dashes
- `attrs.set(hidden=False)` - Remove an attribute

### `attrs.setdefault(**kwargs)`

Sets an attribute only if it doesn't already exist:

```html+jinja
{% do attrs.setdefault(role="button", tabindex=0) %}

<div {{ attrs.render(class="btn") }}>
  {{ content }}
</div>
```

If the user passed `role`, it won't be overridden.

### `attrs.get(name, default=None)`

Gets the value of an attribute:

```html+jinja
{% set variant = "primary" if attrs.get("type") == "submit" else "secondary" %}

<button {{ attrs.render(class="btn btn-" ~ variant) }}>
  {{ content }}
</button>
```

Getting a value doesn't remove the attribute: it is still rendered by `attrs.render()`.

### `attrs.add_class(*classes)`

Adds one or more classes to the end of the class list:

```html+jinja
{% do attrs.add_class("btn", "btn-primary") %}

<button {{ attrs.render() }}>
  {{ content }}
</button>
```

### `attrs.prepend_class(*classes)`

Adds one or more classes to the beginning of the class list:

```html+jinja
{% do attrs.prepend_class("btn") %}

<button {{ attrs.render() }}>
  {{ content }}
</button>
```

This is useful when class order matters (e.g., with utility-first CSS frameworks where the first class should be the base style).

### `attrs.remove_class(*classes)`

Removes one or more classes:

```html+jinja
{% do attrs.remove_class("hidden", "invisible") %}

<div {{ attrs.render() }}>
  {{ content }}
</div>
```

### `attrs.classes`

Returns all the HTML classes as a space-separated string:

```html+jinja
{% if "active" in attrs.classes %}
  <span>This item is active</span>
{% endif %}
```

### `attrs.as_dict`

Returns all attributes as a dictionary:

```html+jinja
{% set all_attrs = attrs.as_dict %}

{% for key, value in all_attrs.items() %}
  <p>{{ key }}: {{ value }}</p>
{% endfor %}
```

The names are the ones of the HTML attributes (`data-id`, `class`).

`attrs` itself is not a list: `{% for name in attrs %}` is an error. Loop over `attrs.as_dict`, or over `attrs | dictsort` to get them sorted.

### `len` and `in`

`attrs | len` is the number of attributes, and `in` tells if it has one. The name can have dashes or underscores:

```html+jinja
{% if "data-id" in attrs %}...{% endif %}
{% if attrs %}it has at least one attribute{% endif %}
```

### With filters

These filters take `attrs` as they take a dict, with the names of the HTML attributes:

```html+jinja
{{ attrs | attr("data-id", default="-") }}
{% for name, value in attrs | dictsort %}...{% endfor %}
{{ attrs | tojson }}
{{ attrs | urlencode }}
```

Unlike `attrs.get()`, `attr` returns the default also when there are no classes: `attrs | attr("class", default="none")`.

### As the arguments of a function

`**attrs` gives the attributes to a Python function as keyword arguments, and `dict(attrs)` makes a dict of them. The names have underscores instead of dashes, and the classes are in `classes`, since `class` and `data-id` can't be the names of arguments:

```python
def icon(name, size="md", classes="", **rest):
    ...
```

```html+jinja
{{ icon(**attrs) }}
```

```python
attrs = Attrs({"data-id": 3, "class": "a b", "hidden": True})
dict(attrs)    # {"data_id": 3, "classes": "a b", "hidden": True}
attrs.as_dict  # {"class": "a b", "data-id": 3, "hidden": True}
```

## Common Patterns

### Button Component

```html+jinja {title="components/button.jx"}
{#def text="Click me", variant="primary" #}

{% do attrs.setdefault(type="button") %}

<button {{ attrs.render(class="btn btn-" ~ variant) }}>
  {{ text }}
</button>
```

```html+jinja {title="usage"}
<Button text="Save" variant="success" id="save-btn" disabled />
<Button text="Send" type="submit" />
```

```html
<button class="btn btn-success" id="save-btn" type="button" disabled>Save</button>
<button class="btn btn-primary" type="submit">Send</button>
```

### Card Component

```html+jinja {title="components/card.jx"}
{#def title="" #}

<div {{ attrs.render(class="card") }}>
  {% if title %}
    <div class="card-header">
      <h3>{{ title }}</h3>
    </div>
  {% endif %}
  <div class="card-body">
    {{ content }}
  </div>
</div>
```

```html+jinja {title="usage"}
<Card title="Welcome" class="shadow-lg" data-card-id="123">
  <p>Card content here</p>
</Card>
```

### Input Component

```html+jinja {title="components/input.jx"}
{#def name, label="", required=false #}

{% do attrs.setdefault(type="text", id=name) %}

<div class="form-group">
  {% if label %}
    <label for="{{ name }}">
      {{ label }}
      {% if required %}<span class="required">*</span>{% endif %}
    </label>
  {% endif %}
  <input name="{{ name }}" {{ attrs.render(class="form-control") }} />
</div>
```

```html+jinja {title="usage"}
<Input
  name="email"
  label="Email Address"
  type="email"
  required
  placeholder="you@example.com"
  autocomplete="email"
/>
```

### Conditional Styling

```html+jinja {title="components/alert.jx"}
{#def message, type="info" #}

{% do attrs.add_class("alert", "alert-" ~ type) %}

{% if type == "error" %}
  {% do attrs.set(role="alert") %}
{% endif %}

<div {{ attrs.render() }}>
  {{ message }}
</div>
```

## Passing Attrs to Child Components

To forward `attrs` to a child component, pass it explicitly:

```html+jinja
{#import "./button.jx" #}
{#def text #}

<div class="button-wrapper">
  <Button text={{ text }} attrs={{ attrs }} />
</div>
```

Now all extra attributes are forwarded:

```html+jinja
<WrappedButton text="Save" class="primary" disabled />
```

**Important:** Don't use `{{ attrs.render() }}` on a component tag. It is an error:

```html+jinja
{# ❌ WRONG - it is an error #}
<Button {{ attrs.render() }} />

{# ✅ CORRECT #}
<Button attrs={{ attrs }} />
```

The child takes, from the forwarded attributes, the ones it declares as arguments, the same as if they were written in its tag: a forwarded `data-id` is its argument `data_id`. The rest are its `attrs`. An attribute written in the tag wins over a forwarded one with the same name.

## Underscore to Dash Conversion

Attribute names with underscores are automatically converted to dashes:

```html+jinja
<Button
  data_user_id="123"
  aria_label="Save document"
  hx_get="/api/save"
/>
```

**Renders as:**

```html
<button aria-label="Save document" data-user-id="123" hx-get="/api/save">
  ...
</button>
```

This is especially useful for:

- `data-*` attributes: `data_id`, `data_action`
- `aria-*` attributes: `aria_label`, `aria_hidden`
- Framework attributes: `hx_get`, `x_show`, `v_if`

## Special Cases

### Taking an Attribute Out

Sometimes you want one of the attributes to go on a different element than the rest. Get its value, and then remove it by setting it to `false`:

```html+jinja
{#def title #}

{% set custom_id = attrs.get("id", "default-id") %}
{% do attrs.set(id=false) %}

<div id="{{ custom_id }}" class="card">
  <h3>{{ title }}</h3>
  <div {{ attrs.render() }}>{# Other attrs go here #}
    {{ content }}
  </div>
</div>
```

### Conditional Attributes

```html+jinja
{#def is_active=false #}

{% if is_active %}
  {% do attrs.add_class("active") %}
  {% do attrs.set(aria_current="true") %}
{% endif %}

<a {{ attrs.render(class="nav-link") }}>
  {{ content }}
</a>
```

### Multiple Elements

You can use attrs on multiple elements, but usually you want different attributes on each:

```html+jinja
{#def title #}

<div class="card">
  <h3 {{ attrs.render() }}>{# Attrs go on the title #}
    {{ title }}
  </h3>
  <div class="body">
    {{ content }}
  </div>
</div>
```

To split them, take out the ones that go elsewhere, as in [Taking an Attribute Out](#taking-an-attribute-out).

## Best Practices

### 1. Always Provide Default Classes

```html+jinja
{# ✅ Good - ensures base styling #}
<button {{ attrs.render(class="btn") }}>

{# ❌ Bad - user must always provide class #}
<button {{ attrs.render() }}>
```

### 2. Use setdefault for Semantic Attributes

```html+jinja
{% do attrs.setdefault(role="button", tabindex=0) %}
<div {{ attrs.render() }}>...</div>
```

This ensures accessibility without preventing user overrides.

### 3. Document Expected Attrs

```html+jinja
{#def text #}
{# Common attrs: class, id, disabled, data-* #}

<button {{ attrs.render(class="btn") }}>
  {{ text }}
</button>
```

### 4. Don't Overuse attrs.set()

```html+jinja
{# ❌ Too much manipulation #}
{% do attrs.set(class="a") %}
{% do attrs.add_class("b") %}
{% do attrs.set(role="button") %}
{% do attrs.setdefault(tabindex=0) %}

{# ✅ Better - do it all at once #}
{% do attrs.set(class="a b", role="button") %}
{% do attrs.setdefault(tabindex=0) %}
```

## Next Steps

- **[Assets](/docs/assets/)** - Learn about CSS and JavaScript management
- **[API: Attrs](/docs/api/attrs/)** - Full API reference for the Attrs class
