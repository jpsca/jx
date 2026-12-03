# Jx

Language support for [Jx](https://jx.scaletti.dev/), the Python library of server-side components.
Requires `jx >= 1.0`.

![Demo](https://raw.githubusercontent.com/jpsca/jx/main/vscode/demo.png)

## Features

### Syntax Highlighting

The extension provides full syntax highlighting for `.jx` files, including:

- Jx pragmas: `{#import ... #}`, `{#def ... #}`, `{#css ... #}`, `{#js ... #}`
- PascalCase component tags (e.g., `<MyComponent>`, `<Card />`)
- Expressions (`{{ ... }}`), statements (`{% ... %}`), and comments (`{# ... #}`)
- Standard HTML (inherited from VS Code's built-in HTML grammar)

### Go-to-Definition

<kbd>Ctrl</kbd>+click (or <kbd>Cmd</kbd>+click on macOS) to jump to a component file. This works from three places:

- **The import path** — click on the string in `{#import "card.jx" #}`
- **The name after `as`** — click on `Panel` in `{#import "card.jx" as Panel #}`
- **A component tag** — click on `<Card>` or `</Card>` anywhere in the template

An import without `as` is named after its file, as Jx does: `user-card.jx` is `<UserCard>`.

The extension resolves paths using your catalog folders (reported by jx itself) and relative paths (`./`, `../`).

Imports and tags come from `jx parse`, run over the editor's buffer, so unsaved edits are what gets parsed — and a `<Button />` written inside a comment or a `{% raw %}` block is correctly not treated as a component tag.

### Diagnostics

The extension runs `jx check` automatically and shows errors inline in the editor. Checks run:

- On save (`.jx` and `.py` files)
- When a `.jx` file is opened
- On startup

Errors appear in the **Problems** panel and as red underlines in the editor, including "did you mean?" suggestions for typos.

### Snippets

Type a prefix and press <kbd>Tab</kbd> to expand:

Prefix     | Expands to
---------- | -----------------------------
`jximport` | `{#import "..." #}`
`jximportas` | `{#import "..." as ... #}`
`jxdef`    | `{#def ... #}`
`jxcss`    | `{#css ... #}`
`jxjs`     | `{#js ... #}`
`jxslot`   | `{% slot name %} ... {% endslot %}`
`jxfill`   | `{% fill name %} ... {% endfill %}`
`jxcomp`   | Full component scaffold (import, css, js, def)

### Formatting

The extension provides document formatting (<kbd>Shift</kbd>+<kbd>Alt</kbd>+<kbd>F</kbd>) by delegating to VS Code's built-in HTML formatter. Your HTML formatting settings (indentation, wrapping, etc.) are respected.

### Auto-Detection

The extension asks jx itself where your components live, rather than working it out from your Python source.

It scans the workspace for a `... = Catalog(...)` assignment to find candidate catalogs, then runs `jx info` on each and uses what the catalog reports: its folders and its custom tags. However the folders were added — a literal string, a `Path`, `settings.BASE_DIR / "components"` — they are found.

If no catalog can be loaded, it falls back to looking for component files inside well-known folder names (`views`, `components`, `templates`).

The scan re-runs whenever a `.py` file is created, changed, or deleted.

If jx is not installed in the selected interpreter, the extension falls back to recognising imports by their shape, so go-to-definition keeps working.


## Installation

Launch VSCode Quick Open (<kbd>Ctrl</kbd>+<kbd>P</kbd>), paste the following command, and press ENTER.

```bash
ext install jpscaletti.jx
```

Or search for "Jx Components" in the Extensions view.

To build it from its code, in the [`vscode` folder of the Jx repo](https://github.com/jpsca/jx/tree/main/vscode):

1. Run `npm install` and `npm run pkg`. This creates a `jx-VERSION.vsix` file.
2. Launch VSCode Quick Command (<kbd>Shift</kbd>+<kbd>Ctrl</kbd>+<kbd>P</kbd>)
3. Run "Extensions: Install from VSIX..." and choose that file.


## Configuration

All settings are optional — the extension works out of the box with auto-detection.

Setting            | Default | Description
------------------ | ------- | ----------------------
`jx.check.enabled` | `true`  | Enable or disable diagnostics
`jx.pythonPath`    | `""`    | Path to the Python interpreter. Auto-detects from the Python extension or `PATH` if empty
`jx.catalogPath`   | `""`    | Import path to your Catalog instance (e.g. `myapp.setup:catalog`). Auto-detects if empty
