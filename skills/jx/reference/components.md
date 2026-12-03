# Components reference

A component is a `.jx` file that works like a typed function: it takes named props, optionally renders content/slots, and produces HTML.

## Anatomy

```html+jinja
{#import "./header.jx" #}              {# 1. imports #}
{#css card.css #}                       {# 2. asset declarations #}
{#js card.js #}
{#def title, subtitle="" #}             {# 3. props #}

<div {{ attrs.render(class="card") }}> {# 4. template #}
  <Header title={{ title }} subtitle={{ subtitle }} />
  <div class="card-body">{{ content }}</div>
</div>
```

All four sections are optional except the template. Order matters: imports/assets/def must come before the template.

## Imports

Jx requires explicit imports — no auto-discovery, no globals. Using `<Button />` without importing it is a compile error.

```html+jinja
{#import "path/to/component.jx" #}
```

The tag name comes from the file name: the words separated by dashes or underscores are joined, each starting with an uppercase letter.

| File | Tag |
|---|---|
| `button.jx` | `<Button>` |
| `user-card.jx` | `<UserCard>` |
| `form_input.jx` | `<FormInput>` |
| `sitemap.xml.jx` | `<Sitemap>` |

The uppercase first letter is how Jx tells `<Card />` (component) from `<div />` (HTML).

### Choosing another name

```html+jinja
{#import "forms/button.jx" as FormButton #}
{#import "nav/button.jx" as NavButton #}
```

Use `as` only when two imports would get the same name, or when the file name can't become a name (`2fa.jx`). The name must start with an uppercase letter and have only letters and numbers. Prefer the short form otherwise.

### Two import styles

| Style | Example | Resolves against |
|---|---|---|
| Absolute | `{#import "button.jx" #}` | A catalog folder |
| Relative | `{#import "./sibling.jx" #}` | The current file's directory |

There are no prefixed imports: `{#import "@ui/button.jx" #}` is an error.

Use **relative imports** for tightly coupled groups — moving the folder doesn't break the imports.

```
components/
  modal/
    modal.jx       {#import "./header.jx" #}
    header.jx      {#import "./close-btn.jx" #}
    close-btn.jx
```

## Props (`{#def ... #}`)

```html+jinja
{#def title, count=0, items: list = [], data: dict = {} #}
```

- **No default → required.** A tag without it is a compile error (`` `<Card>` needs the argument `title` ``).
- **Default → optional.** Any Python literal works (strings, numbers, lists, dicts, etc.). A default can't use a global or another prop.
- **Type annotations are runtime-checked for primitives** (`int`, `str`, `bool`, `list`, `dict`, `tuple`). Containers are checked at the outer level only — `list[str]` checks "is a list", not "all elements are str". Union types and your own classes are not checked. A literal of the wrong type written in a tag (`count="3"` for `count: int`) is a compile error; a value from an expression is checked at render and raises `jx.InvalidPropType`.

### Passing props at call sites

```html+jinja
<Button text="Save" />              {# string literal #}
<Card user={{ current_user }} />    {# any expression #}
<Card count={{ items | len }} />
<Card active={{ true }} />
<Input required />                  {# boolean shorthand for required={{ true }} #}
<Input disabled={{ false }} />      {# explicit false #}
```

### Dash-to-underscore

Dashes in the call site become underscores in the def:

```html+jinja
{#def aria_label, data_id #}

<Button aria-label="Close" data-id="123" />
```

Both `aria-label` and `aria_label` map to `aria_label` inside the component.

## Content & slots

Anything between a component's open/close tags is available as `content`.

```html+jinja title="card.jx"
{#def title #}
<div class="card">
  <h3>{{ title }}</h3>
  <div class="body">{{ content }}</div>
</div>
```

```html+jinja title="usage"
<Card title="Hello">
  <p>This becomes the content.</p>
</Card>
```

### Fallback content

```html+jinja
<div class="body">{{ content or "No content provided" }}</div>
```

### Named slots

For multiple content regions, declare slots in the component, fill them at the call site.

```html+jinja title="modal.jx"
<div class="modal">
  <div class="modal-header">
    {% slot header %}<h3>Default Header</h3>{% endslot %}
  </div>
  <div class="modal-body">{{ content }}</div>
  <div class="modal-footer">
    {% slot footer %}<button>Close</button>{% endslot %}
  </div>
</div>
```

```html+jinja title="usage"
<Modal>
  {% fill header %}<h3>Confirm</h3>{% endfill %}
  <p>Are you sure?</p>
  {% fill footer %}
    <button>Yes</button>
    <button>No</button>
  {% endfill %}
</Modal>
```

Unfilled slots use their default content. An *empty* fill is not the same as no fill: `{% fill header %}{% endfill %}` renders nothing instead of the default. Slots and `content` can be mixed — `content` is just the implicit, unnamed area.

### Was a slot filled?

`slot_filled("name")` lets a component leave out the wrapper of a slot nobody filled:

```html+jinja
{% if slot_filled("footer") %}
  <div class="modal-footer">{% slot footer %}{% endslot %}</div>
{% endif %}
```

For the main content, use `{% if content %}`.

### Choosing between props, `content`, and slots

| Use | When |
|---|---|
| **Prop** | The value is a string/number/bool, you want type validation, or one piece of structured data (e.g. `user={...}`). |
| **`content`** | Single chunk of HTML, varies in shape, the most common "body" of the component. |
| **Slot** | Multiple distinct regions (header/body/footer), each with its own purpose and possibly defaults. |

## Tag syntax

```html+jinja
<Card title="Hello">                {# block syntax — has content #}
  <p>Body</p>
</Card>

<Button text="Click me" />          {# self-closing — no content #}
```

Either block or self-closing form is allowed; pick whichever matches the component's intent.

## File naming convention

A common idiom:

- **File**: kebab-case or snake_case (`tab-group.jx`, `tab_group.jx`); both give the tag `<TabGroup>`.
- **First class on the root element**: CamelCase matching the component's logical name (`class="TabGroup"`).
- **Other classes**: kebab-case (`class="TabGroup tab-group-control"`).

This makes class names self-documenting in DevTools without forcing CamelCase across the whole stylesheet.

## Template syntax

Inside the template: `{{ expr }}`, `{% if %}` / `{% elif %}` / `{% else %}`, `{% for x in items if cond %}` (with `{% else %}` and `loop.index`, `loop.first`, `loop.last`, `loop.length`, `loop.cycle(...)`, `loop.previtem`, `loop.nextitem`), `{% set x = value %}`, `{% do expr %}`, `{% raw %}`, `{% filter name %}`, `{% macro name(args) %}`, and `{%- -%}` whitespace control. Expressions are Python's plus `~` (join as text), filters (`x | name(arg)`), and `.` for both attributes and dict items.

It is not Jinja: read the "Not Jinja" list in `SKILL.md` before using anything else.
