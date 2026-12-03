"""
Tools to validate and inspect components: what the `jx` command runs.

    from jx.tools import check_all

    errors, checked = check_all(catalog)
    for error in errors:
        print(f"{error.file}:{error.line} - {error.message}")

The compiler does the work: `check_all` compiles the catalog to a temporary
folder, so it never writes next to the components, and `parse_source` asks
it for the structure of one file.
"""

import json
import os
import re
import subprocess
import tempfile
from collections import abc
from dataclasses import asdict, dataclass
from difflib import get_close_matches
from pathlib import Path

from .catalog import Catalog, check_compiler, find_compiler, run_compiler


__all__ = [
    "CheckError",
    "catalog_info",
    "check",
    "check_all",
    "info",
    "list_components",
    "parse_source",
]

# An error of the compiler: `/path/to/card.jx:3:8: message`
RX_ERROR = re.compile(r"^(?P<path>.+?):(?P<line>\d+):(?P<col>\d+): (?P<message>.*)$")
# An error of the compiler that has no position: `/path/to/card.jx: message`
RX_FILE_ERROR = re.compile(r"^(?P<path>.+?\.jx): (?P<message>.*)$")
RX_NOT_FOUND = re.compile(r"^Cannot find `(?P<path>[^`]+)`(?: \(looked for (?P<looked>.+)\))?")
RX_NOT_IMPORTED = re.compile(r"^Component `(?P<tag>[^`]+)` is not imported")
RX_NO_FILTER = re.compile(r"^No filter named `(?P<name>[^`]+)`")


@dataclass
class CheckError:
    file: str
    line: int | None
    message: str
    suggestion: str | None = None
    abs_path: str | None = None
    # 0-based, and only set for errors that know where they are.
    col: int | None = None


def get_compiler(catalog: Catalog | None = None) -> str:
    """The catalog's compiler, or the one that comes with Jx."""
    compiler = (catalog.compiler if catalog is not None else None) or find_compiler()
    if not compiler:
        raise FileNotFoundError(
            "No views compiler: this installation of Jx has no `jx/_native/jxc`"
        )
    check_compiler(compiler)
    return compiler


def list_components(catalog: Catalog) -> dict[str, Path]:
    """
    The components of the catalog, `{"sub/card.jx": its path}`, sorted. A
    component that is in two folders is the one of the folder added first,
    as when it is rendered.
    """
    found: dict[str, Path] = {}
    for folder in catalog.folders:
        for path in folder.rglob("*.jx"):
            if path.is_file():
                found.setdefault(path.relative_to(folder).as_posix(), path)
    return dict(sorted(found.items()))


def char_col(lines: list[bytes], line: int, col: int) -> int:
    """From the 1-based column of the compiler, in bytes, to a 0-based one,
    in characters. `lines` are the lines of the source and `line` the
    1-based one the column is in."""
    text = lines[line - 1] if 0 < line <= len(lines) else b""
    return len(text[: col - 1].decode("utf-8", "replace"))


def relpath_to_tag(relpath: str) -> str:
    """
    The name a component is imported with when its `{# import #}` gives
    none, or `""` if the name of its file doesn't make a valid one.

    `"button.jx"` -> `"Button"`, `"ui/close-btn.jx"` -> `"CloseBtn"`

    Must match `ImportName` in `_native/jxutil.pas`.
    """
    name = relpath.rsplit("/", 1)[-1].split(".")[0]
    tag = "".join(part[:1].upper() + part[1:] for part in re.split(r"[-_]+", name))
    return tag if re.fullmatch(r"[A-Z][A-Za-z0-9]*", tag) else ""


def suggest_component(path: str, components: abc.Iterable[str]) -> str | None:
    """A component with a path like this one."""
    matches = get_close_matches(path, list(components), n=1, cutoff=0.6)
    return matches[0] if matches else None


def suggest_tag(
    tag: str, imported: abc.Iterable[str], components: abc.Iterable[str]
) -> str | None:
    """
    What a tag that is not imported was meant to be: a name the file
    imports, written a little differently, or the component it would be
    the name of, to import.
    """
    matches = get_close_matches(tag, [name for name in imported if name != tag], n=1, cutoff=0.6)
    if matches:
        return matches[0]
    by_tag = {relpath_to_tag(relpath): relpath for relpath in components}
    by_tag.pop("", None)
    matches = get_close_matches(tag, list(by_tag), n=1, cutoff=0.6)
    return by_tag[matches[0]] if matches else None


def check_all(catalog: Catalog) -> tuple[list[CheckError], int]:
    """
    Check every component of the catalog.

    Returns the errors and the number of components checked. An error is
    anything that stops a component from compiling: its syntax, an import
    that doesn't exist, a component that is used but not imported, a call
    to a component without an argument it requires or with a literal of
    the wrong type.

    Nothing is written next to the components.
    """
    components = list_components(catalog)
    if not components:
        return [], 0
    compiler = get_compiler(catalog)
    args = [arg for arg in catalog.compiler_args() if not arg.startswith("--output=")]
    with tempfile.TemporaryDirectory(prefix="jx-check-") as output:
        result = run_compiler([compiler, f"--output={output}", *args])

    # by the path as the compiler writes it; Windows doesn't tell `A` from `a`
    by_path = {os.path.normcase(path): relpath for relpath, path in components.items()}
    sources: dict[str, list[bytes]] = {}
    errors: list[CheckError] = []
    seen: set[tuple[str, str | None, str | None, str]] = set()

    for relpath, path in components.items():
        data = path.read_bytes()
        sources[os.path.normcase(path)] = data.split(b"\n")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(
                CheckError(file=relpath, line=None, message="Not valid UTF-8", abs_path=str(path))
            )

    for text in result.stderr.splitlines():
        if text.startswith("jxc: "):
            continue
        m = RX_ERROR.match(text) or RX_FILE_ERROR.match(text)
        if not m:
            continue
        found = m.groupdict()
        key = (found["path"], found.get("line"), found.get("col"), found["message"])
        if key in seen:
            continue  # the error of a component, told again by one that imports it
        seen.add(key)
        abs_path = found["path"]
        error = CheckError(
            file=by_path.get(os.path.normcase(abs_path), abs_path),
            line=None,
            message=found["message"],
            abs_path=abs_path,
        )
        if found.get("line"):
            error.line = int(found["line"])
            error.col = char_col(
                sources.get(os.path.normcase(abs_path), []), error.line, int(found["col"]))
        error.suggestion = suggest(catalog, error, components)
        errors.append(error)

    errors.sort(key=lambda e: (e.file, e.line or 0, e.col or 0))
    return errors, len(components)


def suggest(catalog: Catalog, error: CheckError, components: dict[str, Path]) -> str | None:
    """A "did you mean" for the errors that are often a typo."""
    m = RX_NOT_FOUND.match(error.message)
    if m:
        path = m.group("path")
        if m.group("looked"):
            # a relative import: as a path from its folder, like the others
            looked = Path(m.group("looked"))
            for folder in catalog.folders:
                if looked.is_relative_to(folder):
                    path = looked.relative_to(folder).as_posix()
                    break
        # a component doesn't import itself
        return suggest_component(path, [name for name in components if name != error.file])

    m = RX_NOT_IMPORTED.match(error.message)
    if m and error.abs_path and error.file in components:
        source = Path(error.abs_path).read_text(encoding="utf-8", errors="replace")
        imported = [imp["name"] for imp in parse_source(error.file, source)["imports"]]
        return suggest_tag(m.group("tag"), imported, components)

    m = RX_NO_FILTER.match(error.message)
    if m:
        matches = get_close_matches(m.group("name"), catalog.filter_names, n=1, cutoff=0.6)
        return matches[0] if matches else None
    return None


def format_error(error: CheckError) -> str:
    """A `CheckError` as a line of text."""
    if error.line is not None:
        msg = f"{error.file}:{error.line} - {error.message}"
    else:
        msg = f"{error.file} - {error.message}"
    if error.suggestion:
        msg += f" (did you mean '{error.suggestion}'?)"
    return msg


def check(catalog: Catalog, *, format: str = "text") -> int:
    """
    Check every component of the catalog and print the result, as text or
    as JSON. Returns the exit code: 0, or 1 if there are errors.
    """
    errors, checked = check_all(catalog)

    if format == "json":
        print(json.dumps({"checked": checked, "errors": [asdict(e) for e in errors]}))
        return 1 if errors else 0

    if not checked:
        print("No components found")
        return 1

    by_file: dict[str, list[CheckError]] = {}
    for error in errors:
        by_file.setdefault(error.file, []).append(error)

    for relpath in list_components(catalog):
        file_errors = by_file.pop(relpath, None)
        if file_errors:
            for error in file_errors:
                print(f"✗ {format_error(error)}")
        else:
            print(f"✓ {relpath} - OK")
    for file_errors in by_file.values():
        for error in file_errors:
            print(f"✗ {format_error(error)}")

    total = len(errors)
    print()
    print(
        f"{checked} component{'s' if checked != 1 else ''} checked, "
        f"{total} error{'s' if total != 1 else ''}"
    )
    return 1 if total else 0


# Catalog introspection


def catalog_info(catalog: Catalog) -> dict:
    """
    How the catalog is set up.

    So that a tool does not have to read the Python source of a project to
    find where its components are: it asks the catalog that loads them.
    """
    return {
        "folders": [{"path": str(folder)} for folder in catalog.folders],
        "output": str(catalog.output) if catalog.output is not None else None,
        "autoescape": list(catalog.autoescape),
        "tags": list(catalog.tags),
        "components": list(list_components(catalog)),
    }


def info(catalog: Catalog, *, format: str = "text") -> int:
    """Print how the catalog is set up. Returns the exit code."""
    data = catalog_info(catalog)

    if format == "json":
        print(json.dumps(data))
        return 0

    print(f"components: {len(data['components'])}")
    if data["output"]:
        print(f"output: {data['output']}")
    if data["tags"]:
        print(f"tags: {', '.join(data['tags'])}")
    if not data["folders"]:
        print("folders: none registered")
        return 0
    print("folders:")
    for folder in data["folders"]:
        print(f"  {folder['path']}")
    return 0


# The structure of one file


def parse_source(name: str, source: str, tags: abc.Iterable[str] = ()) -> dict:
    """
    The structure of one component: the imports of its header and the
    component tags it uses, each with where it is in the source.

    It needs no catalog, so it works with the text of an editor that was
    not saved and with a file that is in no project. The imports are
    reported even when the rest of the file does not parse.

    Arguments:
        name:
            How the file is called. It is not read.
        source:
            The text of the component.
        tags:
            The names of the custom tags the component may use
            (`Catalog(tags=...)`): without them, `{% name %}` is an error.

    Returns `{"name", "imports", "tags", "errors"}`. The offsets count
    characters from 0, and an end is the one after the last character; the
    lines count from 1 and the columns from 0. An import without `as` has
    the name its file gives it, and `None` as `name_start` and `name_end`.
    A tag is the opening one. There are no tags when there is an error.
    """
    data = source.encode("utf-8")
    result = subprocess.run(
        [get_compiler(), f"--parse={name}", f"--tags={','.join(tags)}"],
        input=data,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "replace").strip())

    def char(offset: str) -> int:
        return len(data[: int(offset)].decode("utf-8", "replace"))

    lines = data.split(b"\n")
    imports: list[dict] = []
    found_tags: list[dict] = []
    errors: list[dict] = []
    for text in result.stdout.decode("utf-8", "replace").splitlines():
        kind, *fields = text.split("\t")
        if kind == "import":
            start, path_start, path_end = map(char, fields[:3])
            # a name that is not written has no place in the source
            written = fields[3] != "-1"
            imports.append(
                {
                    "name": fields[5],
                    "path": source[path_start:path_end],
                    "start": start,
                    "path_start": path_start,
                    "path_end": path_end,
                    "name_start": char(fields[3]) if written else None,
                    "name_end": char(fields[4]) if written else None,
                }
            )
        elif kind == "tag":
            start, end, line, tag = fields
            found_tags.append(
                {"name": tag, "start": char(start), "end": char(end), "line": int(line)}
            )
        else:
            line, col, message = int(fields[0]), int(fields[1]), "\t".join(fields[2:])
            errors.append({"message": message, "line": line, "col": char_col(lines, line, col)})
    return {"name": name, "imports": imports, "tags": found_tags, "errors": errors}
