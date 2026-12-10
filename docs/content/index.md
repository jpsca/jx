---
title: Home
imports:
  Div: "div.jx"
---

<Div class="home__section home__code">
<Div>
**Before**: strongly coupled, verbose, chaotic&nbsp;😵.
{.caption}

<Tab title="view.html">
```html+jinja
{% extends "layout.html" %}
{% block title %}My title{% endblock %}

{% block body %}
  {% for prod in products %}
  <div class="card product">
    <div class="card_header">
      <img src="{{ url_for(
        'static',
        prod.img_url or 'default.png'
      ) }}" />
      <h1>{{ prod.title }}</h1>
    </div>
    <div class="card_content">
      <div class="product_price">{{ prod.price }}</div>
      {{ prod.description }}
    </div>
  </div>
  {% endfor %}
  {% with items=products %}
    {% include "pagination.html" %}
  {% endwith %}
{% endblock %}
```
</Tab>
</Div>

<Div>
**After**: decoupled, reusable, clean&nbsp;✨.
{.caption}

<Tab title="view.jx">
```html+jinja
{#import "layout.jx" #}
{#import "product.jx" #}
{#import "pagination.jx" #}
{#def products #}

<Layout title="My title">
  {% for product in products %}
    <Product product={{ product }} />
  {% endfor %}
  <Pagination items={{ products }} />
</Layout>
```
</Tab>

<Tab title="product.jx">
```html+jinja
{#import "card.jx" #}
{#def product #}

<Card class="product"
  title={{ product.title }}
  img_url={{ product.img_url }}
>
  <div class="product_price">{{ product.price }}</div>
  {{ product.description }}
</Card>
```
</Tab>

<Tab title="card.jx">
```html+jinja
{#def title, img_url #}

<div {{ attrs.render(class="card") }}>
  <div class="card_header">
    <img src="{{ url_for('static', img_url) }}" />
    <h1>{{ title }}</h1>
  </div>
  <div class="card_content">
    {{ content }}
  </div>
</div>
```
</Tab>
</Div>

</Div>

<Div class="home__section home__actions">
[Get started »](/docs/){ .btn .btn--primary }
</Div>

<Div class="bg">
<Div class="home__section home__spaghetti">
## Say no to spaghetti templates

![Spaghetti code](/assets/images/spaghetti_code.png){ .left width="300" }

Your Python code should be easy to read and maintain.

Yet, template code often breaks even **the most basic standards**: long methods, deep nesting, and mysterious variables everywhere.

With components, **everything is clear**: you know where each piece lives, what states it can be in, and exactly what data it needs.

Try replacing all your templates with components, or just start with one page.
</Div>
</Div>

<Div class="home__section home__better">
## Why are components better?

Compared to Jinja's `{% include %}` or macros:

### ✅ Clear Dependencies

All imports are listed at the top; you can see exactly what a component uses.

### ✅ Composable

Components wrap content naturally using the `{{ content }}` variable or the slots feature, making them easy to nest and combine.

### ✅ Type-Safe

Required arguments are enforced; if you forget to pass a required prop, you get an error when the component is compiled, before anything is rendered.

### ✅ Testable

Each component can be tested independently with different props and content.

### ✅ Portable

With relative imports, you can move entire folders of related components without breaking anything.

### ✅ Encapsulated Assets

Each component can declare its own CSS and JS files, which are automatically collected and rendered.
</Div>