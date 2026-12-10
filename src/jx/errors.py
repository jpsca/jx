__all__ = [
    "ComponentNotCompiledError",
    "ComponentNotFoundError",
    "CompileError",
]

class ComponentNotFoundError(LookupError):
    """No folder of the catalog has a `.jx` or compiled module with that name."""


class ComponentNotCompiledError(LookupError):
    """The `.jx` exists, but its module is missing or older than its sources."""


class CompileError(RuntimeError):
    """The views compiler (jxc) reported errors; the message lists them."""
