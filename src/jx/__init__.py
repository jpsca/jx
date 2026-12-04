"""
Jx: components compiled to Python functions.

The compiler, jxc, is Free Pascal (`jx/_native/`), built as
`jx/_native/jxc`; this package is the runtime the modules it generates
import (`jx.runtime`, `.filters`), and the catalog that compiles and
loads them.
"""

from importlib.metadata import PackageNotFoundError, version

from .attrs import Attrs
from .catalog import Catalog
from .component import Component
from .errors import CompileError, ComponentNotCompiledError, ComponentNotFoundError
from .helpers import dom_id
from .loop import Loop
from .runtime import (
    InvalidPropType,
    concat,
    escape,
    getattr_,
    getitem,
    has_attr,
)


try:
    __version__ = version("jx")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "dev"

__all__ = [
    "Catalog",
    "Component",
    "ComponentNotCompiledError",
    "ComponentNotFoundError",
    "errors",
    "CompileError",
    "Attrs",
    "InvalidPropType",
    "Loop",
    "concat",
    "dom_id",
    "escape",
    "getattr_",
    "getitem",
    "has_attr",
]
