---
title: Clase jx.Catalog
id: 0.11-es-api-catalog
url: /0.11/es/docs/api/catalog/
---

## `class`{ .autodoc-symbol .autodoc-symbol-class } `Catalog`{ .autodoc-name .autodoc-name-class }

:::: div autodoc-short-description
Manager of the components and their global settings.
::::

````python
Catalog(
    folder: str | pathlib.Path | None = None,
    *,
    jinja_env: jinja2.environment.Environment | None = None,
    extensions: list | None = None,
    filters: dict[str, Any] | None = None,
    tests: dict[str, Any] | None = None,
    auto_reload: bool = True,
    asset_resolver: collections.abc.Callable[[str, str], str] | None = None,
    file_ext: str = '.jx',
    bytecode_cache: 'jinja2.BytecodeCache | None' = None,
    **template_globals: Any
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`folder` | Optional folder path to scan for components. It's a shortcut to<br/>calling `add_folder` when only one is used.
`jinja_env` | Optional Jinja2 environment to use for rendering.
`extensions` | Optional extra Jinja2 extensions to add to the environment.
`filters` | Optional extra Jinja2 filters to add to the environment.
`tests` | Optional extra Jinja2 tests to add to the environment.
`auto_reload` | Whether to check the last-modified time of the components files and<br/>automatically re-process them if they change. The performance impact of<br/>leaving it on is minimal, but *might* be noticeable when rendering a<br/>component that uses a large number of child components.
`asset_resolver` | Optional callable that transforms asset URLs for components from<br/>folders registered with an `assets` folder.<br/>Receives `(url, prefix)` and returns the resolved URL.<br/>Only invoked for components whose prefix has a registered assets<br/>folder; all other asset URLs pass through unchanged.
`file_ext` | File extension (including the leading dot) used to discover<br/>component files within registered folders. Defaults to `.jx`.<br/>Set to `.jinja` to keep the legacy naming, or any other value<br/>if you prefer your own convention.
`bytecode_cache` | Optional `jinja2.BytecodeCache` used to keep compiled<br/>components between runs, e.g. `jinja2.FileSystemBytecodeCache()`<br/>or `jinja2.MemcachedBytecodeCache(client)`.<br/><br/>Compiled components are always cached in memory for the life of<br/>the process, so this only pays off across process boundaries:<br/>a restarted server, a worker that did not fork from a warm<br/>parent, a short-lived process. Compiling is the great majority<br/>of the cost of loading a component, so where it applies the<br/>difference is large.<br/><br/>An environment passed as `jinja_env` that already carries a<br/>`bytecode_cache` is used as well; this argument takes<br/>precedence over it.
`**template_globals` | Variables to make available to all components by default.

::::

::::: div autodoc-methods

### `function`{ .autodoc-symbol .autodoc-symbol-function } `add_folder`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Add a folder path from which to search for components, optionally under a prefix.
::::

````python
add_folder(
    path: str | pathlib.Path,
    *,
    prefix: str = '',
    assets: str | pathlib.Path | None = None
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`path` | Absolute path of the folder with component files.
`prefix` | Optional path prefix that all the components in the folder<br/>will have. The default is empty.
`assets` | Optional path to a folder containing CSS/JS assets for<br/>this folder's components. When set, the `asset_resolver`<br/>will be invoked for asset URLs from these components.

::::

:::: div autodoc-long-description
Components without a prefix can be imported as a path relative to the folder,
e.g.: `sub/folder/component.jx` or with a path relative to the component
where it is used: `./folder/component.jx`.

Relative imports cannot go outside the folder.

Components added with a prefix must be imported using the `@prefix/`
syntax: `@prefix/sub/folder/component.jx`. If the importing is
done from within a component with the prefix itself, a relative
import can also be used, e.g.: `./component.jx`.

All the folders added under the same prefix will be treated as if they
were a single folder. This means if you add two folders, under the same prefix,
with a component with the same subpath/filename, the one in the folder
added **first** will be used and the other ignored.

WARNING: You cannot move or delete components files from the folder after
calling this method, but you can call it again to add new components added
to the folder.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `add_package`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Register components (and optionally assets) from an installed Python package.
::::

````python
add_package(
    package_name: str,
    *,
    prefix: str
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`package_name` | The importable package name (e.g. `"my_ui_kit"`).
`prefix` | Prefix for the components (e.g. `"ui"`).

::::

:::: div autodoc-long-description
The package module must expose a `JX_COMPONENTS` attribute pointing to
the components folder (e.g. via `importlib.resources.files`).
It may also expose `JX_ASSETS` pointing to an assets folder.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `add_folder`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Add a folder path from which to search for components, optionally under a prefix.
::::

````python
add_folder(
    path: str | pathlib.Path,
    *,
    prefix: str = '',
    assets: str | pathlib.Path | None = None
) -> None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`path` | Absolute path of the folder with component files.
`prefix` | Optional path prefix that all the components in the folder<br/>will have. The default is empty.
`assets` | Optional path to a folder containing CSS/JS assets for<br/>this folder's components. When set, the `asset_resolver`<br/>will be invoked for asset URLs from these components.

::::

:::: div autodoc-long-description
Components without a prefix can be imported as a path relative to the folder,
e.g.: `sub/folder/component.jx` or with a path relative to the component
where it is used: `./folder/component.jx`.

Relative imports cannot go outside the folder.

Components added with a prefix must be imported using the `@prefix/`
syntax: `@prefix/sub/folder/component.jx`. If the importing is
done from within a component with the prefix itself, a relative
import can also be used, e.g.: `./component.jx`.

All the folders added under the same prefix will be treated as if they
were a single folder. This means if you add two folders, under the same prefix,
with a component with the same subpath/filename, the one in the folder
added **first** will be used and the other ignored.

WARNING: You cannot move or delete components files from the folder after
calling this method, but you can call it again to add new components added
to the folder.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `collect_assets`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Copy all registered package assets to an output folder.
::::

````python
collect_assets(
    output: str | pathlib.Path
) -> list[tuple[str, pathlib.Path]]
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`output` | Destination folder.

::::

:::: div autodoc-long-description
For each prefix that has a registered assets folder, files are
copied to `<output>/<prefix>/`. Returns a list of
`(prefix, relative_path)` tuples for every file copied.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `get_assets_folder`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Return the registered assets folder for a given prefix, or `None`.
::::

````python
get_assets_folder(
    prefix: str
) -> pathlib.Path | None
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`prefix` | The prefix to look up (e.g. `"ui"`).

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `get_component`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Instantiate and return a component object by its relative path.
::::

````python
get_component(
    relpath: str
) -> jx.component.Component
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`relpath` | The path of the component to render, including the extension, relative to its view folder.<br/>e.g.: "sub/component.jx". Always use the forward slash (/) as the path separator.

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `get_component_data`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Get the component data from the cache.
If the file has been updated, the component is re-processed.
::::

````python
get_component_data(
    relpath: str
) -> jx.catalog.CData
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`relpath` | The path of the component to render, including the extension, relative to its view folder.<br/>e.g.: "sub/component.jx". Always use the forward slash (/) as the path separator.

::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `get_signature`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Return a component's signature including its arguments and metadata.
::::

````python
get_signature(
    relpath: str
) -> dict[str, typing.Any]
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`relpath` | The path of the component, including the extension, relative to its view folder.<br/>e.g.: "sub/component.jx". Always use the forward slash (/) as the path separator.

::::

:::: div autodoc-returns
**Returns:**
A dictionary containing:
- required: dict of required argument names mapped to their type (or None)
- optional: dict of optional arguments mapped to (default_value, type or None)
- slots: tuple of slot names
- css: tuple of CSS file URLs
- js: tuple of JS file URLs
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `has`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Return True if a component with the given relative path is registered.
::::

````python
has(
    relpath: str
) -> bool
````

:::: div autodoc-long-description
Does not read the file or recompile — just checks the catalog index.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `list_components`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Return all registered component paths.
::::

````python
list_components() -> list[str]
````

:::: div autodoc-returns
**Returns:**
A list of component relative paths (e.g., ["button.jx", "card.jx"]).
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `render`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Render a component with the given relative path and context.
::::

````python
render(
    relpath: str,
    globals: dict[str, Any] | None = None,
    **kwargs
) -> str
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`relpath` | The path of the component to render, including the extension, relative to its view folder.<br/>e.g.: "sub/component.jx". Always use the forward slash (/) as the path separator.
`globals` | Optional global variables to make available to the component and all its<br/>imported components.
`**kwargs` | Keyword arguments to pass to the component.<br/>They will be available in the component's context but not to its imported components.

::::

:::: div autodoc-returns
**Returns:**
The rendered component as a string.
::::

### `function`{ .autodoc-symbol .autodoc-symbol-function } `render_string`{ .autodoc-name .autodoc-name-function }

:::: div autodoc-short-description
Render a component from a string source.
Works like `render`, but the component is not cached and cannot do relative imports.
::::

````python
render_string(
    source: str,
    globals: dict[str, Any] | None = None,
    **kwargs
) -> str
````

:::: div autodoc-table autodoc-arguments

Argument | Description
-------- | --------
`source` | The Jinja2 source code of the component to render.
`globals` | Optional global variables to make available to the component and all its<br/>imported components.
`**kwargs` | Keyword arguments to pass to the component.<br/>They will be available in the component's context but not to its imported components.

::::

:::: div autodoc-returns
**Returns:**
The rendered component as a string.
::::

:::::
