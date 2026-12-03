---
title: Clase jx.Attrs
id: 0.11-es-api-attrs
url: /0.11/es/docs/api/attrs/
---

## `class`{ .autodoc-symbol .autodoc-symbol-class } `Attrs`{ .autodoc-name .autodoc-name-class }

:::: div autodoc-short-description
Contains all the HTML attributes/properties (a property is an
attribute without a value) passed to a component but that weren't
in the declared attributes list.
::::

````python
Attrs(
    attrs: 'dict[str, t.Any | LazyString]'
) -> None
````

:::: div autodoc-long-description
For HTML classes you can use the name "classes" (instead of "class")
if you need to.

**NOTE**: The string values passed to this class, are not cast to `str` until
the string representation is actually needed, for example when
`attrs.render()` is invoked.
::::

::::: div autodoc-properties

### `attr`{ .autodoc-symbol .autodoc-symbol-attr } `as_dict`{ .autodoc-name .autodoc-name-attr } `property`{ .autodoc-label .autodoc-label-property }

:::: div autodoc-short-description
An ordered dict of all the attributes and properties, both
sorted by name before join.
::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({
"class": "lorem ipsum",
"data_test": True,
"hidden": True,
"aria_label": "hello",
"id": "world",
})
attrs.as_dict
{
    "aria_label": "hello",
    "class": "lorem ipsum",
    "id": "world",
    "data_test": True,
    "hidden": True
}
```


:::

::::

### `attr`{ .autodoc-symbol .autodoc-symbol-attr } `classes`{ .autodoc-name .autodoc-name-attr } `property`{ .autodoc-label .autodoc-label-property }

:::: div autodoc-short-description
All the HTML classes separated by a space.
::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"class": "italic bold bg-blue wide abcde"})
attrs.set(class="bold text-white")
print(attrs.classes)
italic bold bg-blue wide abcde text-white
```


:::

::::

:::::

::::: div autodoc-methods

### `function`{ .autodoc-symbol .autodoc-symbol-function } `add_class`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Adds one or more classes to the end of the list of classes,
if not already present.
::::

````python
add_class(
    *values: str
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`values` | One or more class names to add, separated by spaces.

::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"class": "a b c"})
attrs.add_class("c d")
attrs.as_dict
{"class": "a b c d"}
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `get`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Returns the value of the attribute or property,
or the default value if it doesn't exist.
::::

````python
get(
    name: str,
    default: Any = None
) -> Any
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`name` | The name of the attribute or property to get.
`default` | The default value to return if the attribute or property doesn't exist.

::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"lorem": "ipsum", "hidden": True})

attrs.get("lorem", default="bar")
'ipsum'

attrs.get("foo")
None

attrs.get("foo", default="bar")
'bar'

attrs.get("hidden")
True
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `prepend_class`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Adds one or more classes to the beginning of the list of classes,
if not already present.
::::

````python
prepend_class(
    *values: str
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`values` | One or more class names to add, separated by spaces.

::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"class": "a b c"})
attrs.prepend_class("c d |")
attrs.as_dict
{"class": "d | a b c"}
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `remove_class`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Removes one or more classes from the list of classes.
::::

````python
remove_class(
    *names: str
) -> None
````

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"class": "a b c"})
attrs.remove_class("c", "d")
attrs.as_dict
{"class": "a b"}
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `render`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Renders the attributes and properties as a string.
::::

````python
render(
    **kw
) -> str
````

:::: div autodoc-long-description
Any arguments you use with this function are merged with the existing
attributes/properties by the same rules as the `Attrs.set()` function:

- Pass a name and a value to set an attribute (e.g. `type="text"`)
- Use `True` as a value to set a property (e.g. `disabled`)
- Use `False` to remove an attribute or property
- If the attribute is "class", the new classes are appended to
  the old ones (if not repeated) instead of replacing them.
- The underscores in the names will be translated automatically to dashes,
  so `aria_selected` becomes the attribute `aria-selected`.

To provide consistent output, the attributes and properties
are sorted by name and rendered like this:
`<sorted attributes> + <sorted properties>`.

Values are HTML-escaped, unless they are markup objects (those with an
`__html__` method, e.g. the result of Jinja's `|safe`), which are used
as-is.
::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"class": "ipsum", "data_good": True, "width": 42})

attrs.render()
'class="ipsum" width="42" data-good'

attrs.render(class="abc", data_good=False, tabindex=0)
'class="abc ipsum" width="42" tabindex="0"'  # render classes come first
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `set`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Sets an attribute or property
::::

````python
set(
    **kw
) -> None
````

:::: div autodoc-long-description
- Pass a name and a value to set an attribute (e.g. `type="text"`)
- Use `True` as a value to set a property (e.g. `disabled`)
- Use `False` to remove an attribute or property
- If the attribute is "class", the new classes are appended to
  the old ones (if not repeated) instead of replacing them.
- The underscores in the names will be translated automatically to dashes,
  so `aria_selected` becomes the attribute `aria-selected`.
::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"secret": "qwertyuiop"})
attrs.set(secret=False)
attrs.as_dict
{}

attrs.set(unknown=False, lorem="ipsum", count=42, data_good=True)
attrs.as_dict
{"count":42, "lorem":"ipsum", "data_good": True}

attrs = Attrs({"class": "b c a"})
attrs.set(class="c b f d e")
attrs.as_dict
{"class": "b c a f d e"}
```


:::

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `setdefault`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Adds an attribute, but only if it's not already present.
::::

````python
setdefault(
    **kw
) -> None
````

:::: div autodoc-long-description
The underscores in the names will be translated automatically to dashes,
so `aria_selected` becomes the attribute `aria-selected`.
::::

:::: div autodoc-examples
**Example:**

::: div
```python
attrs = Attrs({"lorem": "ipsum"})
attrs.setdefault(tabindex=0, lorem="meh")
attrs.as_dict
# "tabindex" changed but "lorem" didn't
{"lorem": "ipsum", tabindex: 0}
```


:::

::::

:::::
