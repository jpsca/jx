import os
import types
import typing as t
from collections import abc
from pathlib import Path

from markupsafe import Markup


class Component:
    """
    A loaded component module.

    `render` is the generated function. The asset helpers mirror the ones Jx
    puts in the `assets` global of every top-level render.
    """

    __slots__ = (
        "relpath",
        "path",
        "module",
        "mtime_ns",
        "sources",
        "escaped",
        "_path_str",
        "_assets",
    )

    def __init__(
        self, relpath: str, path: Path, module: types.ModuleType, mtime_ns: int,
    ) -> None:
        self.relpath = relpath
        self.path = path
        self.module = module
        self.mtime_ns = mtime_ns
        # Plain strings: with auto_reload these are stat'ed on every render,
        # and os.stat on a str skips the Path machinery.
        self._path_str = os.fspath(path)
        self.sources = tuple(
            os.path.join(path.parent, s) for s in getattr(module, "SOURCES", ())
        )
        self._assets: dict[str, abc.Callable] | None = None
        # Compiled with autoescape: its output is markup.
        self.escaped: bool = getattr(module, "ESCAPED", False)

    def render(self, **kwargs: t.Any) -> str:
        html = self.module.render(**kwargs)
        return Markup(html) if self.escaped else html

    def collect_css(self) -> list[str]:
        return list(self.module.CSS)

    def collect_js(self) -> list[str]:
        return list(self.module.JS)

    def render_css(self) -> Markup:
        return Markup(
            "\n".join(
                f'<link rel="stylesheet" href="{url}">' for url in self.collect_css()
            )
        )

    def render_js(self, module: bool = True, defer: bool = True) -> Markup:
        html = []
        for url in self.collect_js():
            if module:
                html.append(f'<script type="module" src="{url}"></script>')
            elif defer:
                html.append(f'<script src="{url}" defer></script>')
            else:
                html.append(f'<script src="{url}"></script>')
        return Markup("\n".join(html))

    def render_assets(self, module: bool = True, defer: bool = True) -> Markup:
        return Markup(
            "\n".join(
                [self.render_css(), self.render_js(module=module, defer=defer)]
            ).strip()
        )

    def assets(self) -> dict[str, abc.Callable]:
        """The `assets` global. Built once: every render of this component shares it."""
        if self._assets is None:
            self._assets = {
                "collect_css": self.collect_css,
                "collect_js": self.collect_js,
                "render_css": self.render_css,
                "render_js": self.render_js,
                "render": self.render_assets,
            }
        return self._assets
