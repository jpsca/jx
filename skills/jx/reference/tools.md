# Tools reference

The `jx` command has four subcommands: `check`, `info`, `parse` and `migrate`.

The output is UTF-8 on every system, and so is the source `jx parse --stdin` reads.

## `jx check` validator

Compiles every component of a catalog and lists all the mistakes, without rendering anything and without writing files next to the components. Use it locally and in CI.

```sh
jx check myapp.setup:catalog
jx check docs/docs.py:catalog
```

The argument is `module.path:attribute` or `path/to/file.py:attribute`. Jx imports the module/file and uses the named attribute as the `Catalog` instance.

### What it catches

| Check | Example |
|---|---|
| Syntax | A tag or block never closed, a statement that doesn't exist (`{% include %}`). |
| Imports | `{#import "buton.jx" #}` of a file that doesn't exist. |
| Used-but-not-imported tags | `<Button />` without an import. |
| Arguments | A component used without a required prop, or with a literal of the wrong type. |
| Filters | `{{ x \| lenght }}` — a filter that doesn't exist. |
| Typo suggestions | "did you mean 'dialogs/dialog.jx'?" / "did you mean 'Button'?" / "did you mean 'len'?" |

It reports every issue across every component, not just the first.

### Output formats

**Text** (default):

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

Exit code `1` if there are errors, `0` if none.

**JSON** (for editor integrations):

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
    }
  ]
}
```

Lines start at 1, columns at 0. `suggestion` is `null` when there is none.

### Programmatic API

```python
from jx import Catalog
from jx.tools import check, check_all

catalog = Catalog("components/")

errors, checked = check_all(catalog)
for error in errors:
    print(f"{error.file}:{error.line} - {error.message}")

# Or run a full check with formatted output:
exit_code = check(catalog, format="text")
```

`check_all` returns `(errors, checked_count)`. A good test for any project:

```python
from jx.tools import check_all
from myapp.setup import catalog

def test_components_have_no_mistakes():
    errors, _ = check_all(catalog)
    assert errors == []
```

### CI usage

```yaml
# .github/workflows/ci.yml (excerpt)
- name: Validate Jx components
  run: |
    uv run jx check myapp.setup:catalog
```

## `jx info`

How a catalog is set up: its folders and its components.

```sh
jx info myapp.setup:catalog
jx info --format json myapp.setup:catalog
```

```json
{
  "folders": [{"path": "/srv/myapp/components"}],
  "output": null,
  "autoescape": ["html", "jx", "xml"],
  "tags": ["cache"],
  "components": ["button.jx", "card.jx", "dialogs/dialog.jx"]
}
```

Use it to list the components of a project instead of reading its Python code.

## `jx parse`

The structure of one file: its imports and the component tags it uses, with their positions. It needs no catalog.

```sh
jx parse components/page.jx                 # JSON
jx parse components/page.jx --format text
jx parse components/page.jx --stdin < buffer.txt
jx parse components/page.jx --tags cache,frame   # the custom tags it uses
```

## `jx migrate` (from JinjaX)

Turns the `.jinja` components of a JinjaX project into `.jx` components. Interactive: it asks for the folders (and the prefix of each), the static folder and its URL prefix.

```sh
jx migrate --dry-run   # only show what would change
jx migrate             # copies the files to ./jx-backups/ first; --no-backup skips it
```

It adds the imports, converts `content("name")` / `_slot` to `{% slot %}` / `{% fill %}`, moves co-located CSS/JS to the static folder, moves the components of a prefixed folder into a subfolder named as the prefix, rewrites `| length`, `| string` and `is defined`, and lists what doesn't compile yet ("Left to fix by hand"). The Python side (creating the `Catalog`, passing globals) is migrated by hand.

## VSCode extension

Install `jpscaletti.jx` (Quick Open: `Ctrl+P`, paste `ext install jpscaletti.jx`).

It is called "Jx Components" in the Marketplace. Its code is in the `vscode/` folder of https://github.com/jpsca/jx

### Features

- **Syntax highlighting** for Jx pragmas (`{#import #}`, `{#def #}`, `{#css #}`, `{#js #}`), PascalCase component tags, expressions/statements/comments, and inherited HTML.
- **Go-to-Definition**: `Ctrl/Cmd+click` on an import path, the name after `as`, or a component tag (`<Card>` / `</Card>`) jumps to the file. Folders and custom tags come from `jx info`; imports and tags from `jx parse`.
- **Diagnostics**: runs `jx check` on save and on open. Errors show in the **Problems** panel and as red underlines, with "did you mean?" suggestions for typos.
- **Snippets**:

| Prefix | Expands to |
|---|---|
| `jximport` | `{#import "..." #}` |
| `jximportas` | `{#import "..." as ... #}` |
| `jxdef` | `{#def ... #}` |
| `jxcss` | `{#css ... #}` |
| `jxjs` | `{#js ... #}` |
| `jxslot` | `{% slot name %} ... {% endslot %}` |
| `jxfill` | `{% fill name %} ... {% endfill %}` |
| `jxcomp` | Full component scaffold (import, css, js, def) |

- **Formatting**: `Shift+Alt+F` delegates to VS Code's built-in HTML formatter.

### Configuration

All settings are optional.

| Setting | Default | Description |
|---|---|---|
| `jx.check.enabled` | `true` | Toggle diagnostics. |
| `jx.pythonPath` | `""` | Python interpreter. Auto-detects from the Python extension or `PATH` if empty. |
| `jx.catalogPath` | `""` | `myapp.setup:catalog` — overrides auto-detection. |
