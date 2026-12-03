---
title: Components
description: Building components with Jx
---

A component is a reusable piece of a page that works like a function. It can take arguments, render content, and be combined with other components to build a whole interface.

Think of components as the building blocks of your interface: buttons, cards, forms, layouts. Anything you use more than once or want to keep organized.

## Creating a Component

A component is a file with a `.jx` extension:

```html+jinja {title="components/button.jx"}
{#def text #}

<button class="btn">{{ text }}</button>
```

### Anatomy of a Component

A complete component can have these parts:

```html+jinja {title="components/card.jx"}
{#import "./header.jx" #}
{#css card.css #}
{#js card.js #}
{#def title, subtitle="" #}

<div class="card">
  <Header title={{ title }} subtitle={{ subtitle }} />
  <div class="card-body">
    {{ content }}
  </div>
</div>
```

From top to bottom:

1. **Imports** - Other components this one uses
2. **Assets** - CSS and JS files
3. **Arguments** - Data the component accepts
4. **Template** - The HTML to render

All parts are optional except the template.

## Using Components

Import a component, then use it like an HTML tag:

```html+jinja
{#import "button.jx" #}
{#import "card.jx" #}

<Card title="Welcome">
  <p>Hello world!</p>
  <Button text="Click me" />
</Card>
```

**Block syntax** for components with content:

```html+jinja
<Card title="Hello">
  <p>Content goes here</p>
</Card>
```

**Self-closing syntax** for components without content:

```html+jinja
<Button text="Click me" />
```

---

## Imports

A component must be imported before it is used.

### Basic Syntax

```html+jinja
{#import "path/to/component.jx" #}
```

The name of the tag comes from the name of the file. The words separated by dashes or underscores are joined, each one starting with an uppercase letter:

| File | Tag |
|---|---|
| `button.jx` | `<Button>` |
| `user-card.jx` | `<UserCard>` |
| `form_input.jx` | `<FormInput>` |
| `sitemap.xml.jx` | `<Sitemap>` |

The name always starts with an uppercase letter, to tell components apart from HTML:

```html+jinja
<UserCard />   {# Component #}
<div />        {# HTML #}
```

### Choosing Another Name

To give the component a name of your choice, add `as` and the name:

```html+jinja
{#import "forms/button.jx" as FormButton #}
{#import "nav/button.jx" as NavButton #}

<FormButton text="Save" />
<NavButton text="Home" />
```

You need it when two imports would have the same name, as in the example, or when the name of the file can't be turned into a name, like `2fa.jx`.

The name must start with an uppercase letter and have only letters and numbers.

### Absolute Imports

Paths from a folder of the catalog:

```html+jinja
{#import "components/button.jx" #}
{#import "layouts/base.jx" #}
```

Use them for the components shared across your project.

### Relative Imports

Paths from the folder of the current file:

```html+jinja
{#import "./sibling.jx" #}
{#import "../parent/component.jx" #}
{#import "./subfolder/child.jx" #}
```

Use them for components that belong together. You can move the whole folder and the imports between them still work.

**Example structure:**

```
components/
  modal/
    modal.jx       {#import "./header.jx" #}
    header.jx      {#import "./close-btn.jx" #}
    close-btn.jx
```

---

## Arguments

Components accept arguments to customize what they render.

### Declaring Arguments

Use `{#def ... #}` at the top of your component:

```html+jinja
{#def title, count=0 #}

<h2>{{ title }}: {{ count }}</h2>
```

- `title` - Required (no default)
- `count` - Optional (defaults to `0`)

### Default Values

Defaults can be any Python value: strings, numbers, booleans, lists, dicts, etc.

```html+jinja
{#def
  name,
  count=0,
  active=true,
  items=[],
  config={}
#}
```

A default can't use a global or another argument.

### Type Annotations

Arguments can also have a type:

```html+jinja
{#def
  title: str,
  count: int = 0,
  items: list[str] = [],
  data: dict[str, int] = {}
#}
```

For the basic types (`int`, `str`, `bool`, `list`, `dict`, etc.), Jx checks that the values the component receives are of that type. If one isn't, it raises `jx.InvalidPropType`.

**The check is limited to simple types**. For an argument with a type like `list[str]`, Jx only checks that the value is a list, not that its elements are strings. The same is true for `dict[str, int]`, `tuple[int, ...]`, etc. Types that are not basic, like your own classes or `int | str`, are not checked.

### Passing Arguments

**Strings** use quotes:

```html+jinja
<Button text="Click me" />
```

**Expressions** use `{{ }}`:

```html+jinja
<Card
  user={{ current_user }}
  count={{ items | len }}
  active={{ true }}
  items={{ [1, 2, 3] }}
/>
```

**Booleans** can use the HTML shorthand for `true`:

```html+jinja
<Input required />          {# Same as required={{ true }} #}
<Input disabled={{ false }} />
```

### Dash to Underscore

Dashes in attribute names become underscores:

```html+jinja
{#def aria_label, data_id #}
```

```html+jinja
<Button aria-label="Close" data-id="123" />
```

Both `aria-label` and `aria_label` are the argument `aria_label`.

### Mistakes Found Before Rendering

Jx checks how each component is used when it compiles your components. Using one without an argument it requires, or with a value of the wrong type written in the tag, is an error that tells you the file, the line and the column:

```
components/page.jx:4:1: `<Card>` needs the argument `title` (card.jx)
components/page.jx:5:19: `count` of `<Card>` expects int, got str (card.jx)
```

Values that come from an expression, like `count={{ total }}`, are checked when the component is rendered.

---

## Content & Slots

Components can wrap the content written between their tags.

### The `content` Variable

Everything between the tags of a component is available as `content`:

```html+jinja {title="components/card.jx"}
{#def title #}

<div class="card">
  <h3>{{ title }}</h3>
  <div class="body">{{ content }}</div>
</div>
```

```html+jinja {title="usage"}
<Card title="Hello">
  <p>This becomes the content!</p>
</Card>
```

### Fallback Content

Provide a default for when no content is passed:

```html+jinja
<div class="body">
  {{ content or "No content provided" }}
</div>
```

### Named Slots

For more than one content area, use named slots.

**Define slots** in the component with `{% slot %}`:

```html+jinja {title="components/modal.jx"}
<div class="modal">
  <div class="modal-header">
    {% slot header %}
      <h3>Default Header</h3>
    {% endslot %}
  </div>
  <div class="modal-body">
    {{ content }}
  </div>
  <div class="modal-footer">
    {% slot footer %}
      <button>Close</button>
    {% endslot %}
  </div>
</div>
```

**Fill slots** when using the component with `{% fill %}`:

```html+jinja {title="usage"}
<Modal>
  {% fill header %}
    <h3>Confirm</h3>
  {% endfill %}

  <p>Are you sure?</p>

  {% fill footer %}
    <button>Yes</button>
    <button>No</button>
  {% endfill %}
</Modal>
```

A slot that is not filled renders its default content. An *empty* fill is not the same as a slot that is not filled: `{% fill header %}{% endfill %}` renders nothing instead of the default.

The content of a fill is only rendered when the component reaches its `{% slot %}`. If the slot is inside an `{% if %}` that is false, the fill never runs.

### Checking if a Slot Was Filled

`slot_filled("name")` tells a component whether a slot was filled. Use it to leave out the HTML around a slot nobody filled:

```html+jinja {title="components/modal.jx"}
<div class="modal">
  <div class="modal-body">
    {{ content }}
  </div>
  {% if slot_filled("footer") %}
    <div class="modal-footer">
      {% slot footer %}{% endslot %}
    </div>
  {% endif %}
</div>
```

An empty fill counts as filled. For the main content you don't need it: use `{% if content %}`.

### When to Use Slots vs Arguments

#### Use Arguments When:

- The content is a single value
- You want it to be checked

```html+jinja
{#def title, count #}
<h2>{{ title }}: {{ count }}</h2>
```

#### Use Content When:

- The content is HTML
- There's one main content area
- You want to be free in what gets passed

```html+jinja
{#def title #}
<div class="card">
  <h2>{{ title }}</h2>
  {{ content }}
</div>
```

#### Use Named Slots When:

- You need more than one content area
- Each area has its own purpose
- You might want a default for each area

```html+jinja
<div class="panel">
  <header>{% slot header %}Default{% endslot %}</header>
  <main>{{ content }}</main>
  <footer>{% slot footer %}Default{% endslot %}</footer>
</div>
```

## Validation

Jx includes a command to check all your components at once:

```bash
jx check myapp.setup:catalog
```

It finds imports of files that don't exist, components used without being imported, typos, and more. See the [Validator](/docs/tools/check/) page for details.

## Next Steps

- **[Syntax](/docs/syntax/)** - What you can write inside a component
- **[Attrs](/docs/attrs/)** - The HTML attributes a component doesn't declare
