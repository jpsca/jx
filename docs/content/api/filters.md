---
title: Builtin Filters
---

These are invoked with the pipe (`|`) syntax, for example:

```html+jinja
{{ "hello" | capitalize }}
{{ [1, 2, 3]|join('|') }}
```

## Text

### capitalize

Capitalize a value. The first character will be uppercase, all others lowercase.

### escape

Replace the characters `&`, `<`, `>`, `'`, and `"` in the string with HTML-safe sequences. Use this if you need to display text that might contain such characters in HTML.

If the object has an `__html__` method, it is called and the return value is assumed to already be safe for HTML.

You can also use the alias `e` instead.

### indent

<Autodoc src="jx.filters.do_indent" hide_name />

### replace

<Autodoc src="jx.filters.do_replace" hide_name />

### safe

Mark a value as safe HTML, preventing it from being escaped.

### str

Convert an object to a string if it isn’t already.
  This preserves a `Markup` string rather than converting
  it back to a basic string, so it will still be marked as
  safe and won’t be escaped again.

### striptags

Strip HTML tags from a string and unescape HTML entities.

### title

Convert a string to title case.

### tojson

<Autodoc src="jx.filters.do_tojson" hide_name />

### trim

Trim leading and trailing characters from a string.

### truncate

<Autodoc src="jx.filters.do_truncate" hide_name />

### lower

Convert a string to lowercase.

### upper

Convert a string to uppercase.

### urlencode

URL-encode a string or an iterable of key-value pairs.

### wordcount

Count the number of words in a string.

### wordwrap

<Autodoc src="jx.filters.do_wordwrap" hide_name />

---

## Numbers

### abs

Return the absolute value of the argument.

### float

<Autodoc src="jx.filters.do_float" hide_name />

### int

<Autodoc src="jx.filters.do_int" hide_name />

### max

<Autodoc src="jx.filters.do_max" hide_name />

### min

<Autodoc src="jx.filters.do_min" hide_name />

### round

<Autodoc src="jx.filters.do_round" hide_name />

### range

<Autodoc src="jx.filters.do_range" hide_name />

### sum

<Autodoc src="jx.filters.do_sum" hide_name />

---

## Objects & Collections

### attr

<Autodoc src="jx.filters.do_attr" hide_name />

### batch

<Autodoc src="jx.filters.do_batch" hide_name />

### default

<Autodoc src="jx.filters.do_default" hide_name />

### dictsort

<Autodoc src="jx.filters.do_dictsort" hide_name />

### enumerate

Enumerate a given iterable, starting from the specified index.

### first

Return the first item of the given iterable, or `None` if it is empty.

```html+jinja
{{ [1, 2, 3] | first }}
{# =>  1 #}
```

### groupby

<Autodoc src="jx.filters.do_groupby" hide_name />

### join

<Autodoc src="jx.filters.do_join" hide_name />

### last

<Autodoc src="jx.filters.do_last" hide_name />

### len

Return the length of the given value.

### list

<Autodoc src="jx.filters.do_list" hide_name />

### map

Applies a filter to each item of a list, or of anything else you can loop over.
Pass the name of the filter, and its arguments after it:

```html+jinja
{{ titles | map("upper") | join(", ") }}
{{ prices | map("round", 2) | join(", ") }}
```

Instead of the name of a filter you can pass a function, or anything else
you can call, that the component has: a global or one of its arguments.
Each item is its first argument.

```html+jinja
{# def format_price #}
{{ prices | map(format_price) | join(", ") }}
```

To get an attribute of each item, use the [`attr`](#attr) filter instead:
`users | attr("name")`.

### random

Return a random item from the sequence.

### reverse

Reverse an iterable.

### slice

<Autodoc src="jx.filters.do_slice" hide_name />

### sort

<Autodoc src="jx.filters.do_sort" hide_name />

### unique

<Autodoc src="jx.filters.do_unique" hide_name />

### zip

<Autodoc src="jx.filters.do_zip" hide_name />
