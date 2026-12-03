from pathlib import Path

from jx import Catalog


def cache(key, *, caller, template):
    return caller()


catalog = Catalog(Path(__file__).parent / "components", tags={"cache": cache})
