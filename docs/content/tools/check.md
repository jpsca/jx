---
title: Command line
description: Command-line tools for validating and inspecting Jx components
---

Jx includes a command, `jx`, to check your components. It finds mistakes without rendering anything, which makes it useful in your tests and in CI.

Tell it where your catalog is, with the path to import it. The format is `module.path:attribute`: the module is imported and the attribute is the `Catalog`.

```sh
jx check myapp.setup:catalog
```

You can also use `path/to/file.py:attribute`:

```sh
jx check myapp/setup.py:catalog
```


## What It Checks

`jx check` compiles every component of the catalog and lists all the mistakes it finds:

1. **Syntax** - a tag or a block that was never closed, a statement that doesn't exist.
2. **Imports** - an import of a file that doesn't exist.
3. **Components that were not imported** - a tag like `<Button />` without its import.
4. **Arguments** - a component used without an argument it requires, or with a value of the wrong type written in the tag.
5. **Filters** - a filter that doesn't exist.

For the mistakes that are often a typo, it suggests what you may have meant.

Nothing is written next to your components.


## Output Formats

### Text (default)

```sh
jx check myapp.setup:catalog
```

```
✓ button.jx - OK
✓ card.jx - OK
✓ dialogs/dialog.jx - OK
✗ modal.jx:1 - Cannot find `dialog.jx` in any of the folders (did you mean 'dialogs/dialog.jx'?)
✗ page.jx:4 - Component `Buton` is not imported; add `{# import "..." as Buton #}` (did you mean 'Button'?)
✗ page.jx:5 - `<Button>` needs the argument `text` (button.jx)
✗ page.jx:6 - No filter named `lenght` (did you mean 'len'?)

5 components checked, 4 errors
```

The command ends with the exit code `1` if there are errors, and `0` if there are none.

### JSON

```sh
jx check --format json myapp.setup:catalog
```

```json
{
  "checked": 5,
  "errors": [
    {
      "file": "page.jx",
      "abs_path": "/path/to/components/page.jx",
      "line": 4,
      "col": 0,
      "message": "Component `Buton` is not imported; add `{# import \"...\" as Buton #}`",
      "suggestion": "Button"
    },
    {
      "file": "page.jx",
      "abs_path": "/path/to/components/page.jx",
      "line": 6,
      "col": 11,
      "message": "No filter named `lenght`",
      "suggestion": "len"
    }
  ]
}
```

Each error has the line and the column where it is, so an editor can underline the exact spot. The lines start at 1 and the columns at 0. `suggestion` is `null` when there is none.

## Using It From Python

You can also check a catalog from your own code, for example in a test:

```python
from jx import Catalog
from jx.tools import check, check_all

catalog = Catalog("components/")

# Get the errors
errors, checked = check_all(catalog)
for error in errors:
    print(f"{error.file}:{error.line} - {error.message}")

# Or print them as the command does. It returns the exit code
exit_code = check(catalog, format="text")
```

```python {title="tests/test_components.py"}
from jx.tools import check_all
from myapp.setup import catalog


def test_components_have_no_mistakes():
    errors, _ = check_all(catalog)
    assert errors == []
```


## Inspecting a Catalog

`jx info` tells you how a catalog is set up: the folders it looks in, and the components it has.

```sh
jx info myapp.setup:catalog
```

```
components: 5
tags: cache
folders:
  /srv/myapp/components
```

```sh
jx info --format json myapp.setup:catalog
```

```json
{
  "folders": [
    {"path": "/srv/myapp/components"}
  ],
  "output": null,
  "autoescape": ["html", "jx", "xml"],
  "tags": ["cache"],
  "components": ["button.jx", "card.jx", "dialogs/dialog.jx", "modal.jx", "page.jx"]
}
```

It exists so a tool, like an editor extension, doesn't have to read your Python code to find where the components are. However the folders were added, the catalog itself is the one answering.


## Inspecting a Component

`jx parse` tells you the structure of one component: what it imports and the component tags it uses, with their position in the file.

```sh
jx parse components/page.jx --format text
```

```
import button.jx as Button
4: <Buton>
5: <Button>
```

It doesn't need a catalog, so it works on any file. Use `--stdin` to parse the text of an editor that was not saved yet. The path is only used as its name:

```sh
jx parse components/page.jx --stdin < buffer.txt
```

The text must be UTF-8. What the `jx` command prints is UTF-8 too, on every system.

If the component uses [custom tags](/docs/catalog/#custom-tags), list them with `--tags`:

```sh
jx parse components/page.jx --tags cache,frame
```

The default format is JSON:

```json
{
  "name": "components/page.jx",
  "imports": [
    {
      "name": "Button", "path": "button.jx", "start": 0,
      "path_start": 10, "path_end": 19,
      "name_start": null, "name_end": null
    }
  ],
  "tags": [
    {"name": "Buton", "start": 40, "end": 58, "line": 4},
    {"name": "Button", "start": 59, "end": 69, "line": 5}
  ],
  "errors": []
}
```

Three things are worth knowing:

- `name_start` and `name_end` are where the name after `as` is. They are `null` when the import has no `as`, like `{#import "button.jx" #}`.
- A `<Button />` written inside a comment or a `{% raw %}` block is not reported: it is not a tag.
- A file with a mistake still reports the imports of its header, along with the error.

The exit code is `1` when the file has an error, in either format.


## Migrating From JinjaX

`jx migrate` turns the components of a JinjaX project into Jx components. See [Migrating from JinjaX](/docs/from-jinjax/#migration-guide).

```sh
jx migrate --dry-run
```
