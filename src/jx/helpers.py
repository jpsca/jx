"""
Helpers every component can use, as globals of the catalog.
"""

import inspect
import re
import secrets
import typing as t


__all__ = ["dom_id"]

JOINER = "_"
RANDOM_BYTES = 6

_rx_acronym = re.compile(r"([A-Z]+)([A-Z][a-z])")
_rx_word = re.compile(r"([a-z\d])([A-Z])")


def dom_id(*parts: t.Any, random: bool = False) -> str:
    """An id for an HTML element, made from objects and/or strings.

    The parts are joined with underscores. A string or a whole number is
    used as it is. An object gives the name of its class and its key:

    ```python
    dom_id(post)                     # => "post_45"
    dom_id(post, "edit")             # => "post_45_edit"
    dom_id("row", 3)                 # => "row_3"
    ```

    Without a key, the name of the class is prefixed with "new_" instead:

    ```python
    dom_id(Post())  # => "new_post"
    ```

    The key of an object is what its `to_key()` method returns, if it has one.
    Otherwise, what its `get_id()` method returns, if it has one.
    If it has neither, on it is the first of its `_pk`, `pk` or `id`
    attributes that is not `None`.
    A key that is a tuple has its parts joined with underscores.

    A class, instead of an instance, gives only its name:

    ```python
    dom_id(Post)            # => "post"
    dom_id(Post, "custom")  # => "post_custom"
    ```

    With `random=True` the id ends with a different random text each time, for
    an element that needs an id nobody else has to know:

    ```python
    dom_id("input", "email", random=True)  # => "input_email_3f2a9c1b04d7"
    dom_id(random=True)                    # => "id_3f2a9c1b04d7"
    ```

    Arguments:
        parts:
            Strings, whole numbers, objects or classes.
        random:
            Add a random text at the end.

    """
    result = [_part(part) for part in parts]
    if random:
        if not result:
            result.append("id")
        result.append(secrets.token_hex(RANDOM_BYTES))
    elif not result:
        raise TypeError("dom_id() needs at least one part, or `random=True`")
    return JOINER.join(result)


def _part(part: t.Any) -> str:
    if isinstance(part, str):
        return part
    if isinstance(part, int) and not isinstance(part, bool):
        return str(part)
    if inspect.isclass(part):
        return _underscore(part.__name__)
    name = _underscore(type(part).__name__)
    key = _key(part)
    return f"{name}{JOINER}{key}" if key else f"new{JOINER}{name}"


def _underscore(name: str) -> str:
    """`UserProfile` -> `user_profile`, `HTTPRequest` -> `http_request`."""
    name = _rx_acronym.sub(r"\1_\2", name)
    name = _rx_word.sub(r"\1_\2", name)
    return name.lower()


def _extract_key(obj: t.Any) -> t.Any:
    to_key = getattr(obj, "to_key", None)
    if to_key is not None and callable(to_key):
        return to_key()

    get_id = getattr(obj, "get_id", None)
    if get_id is not None and callable(get_id):
        return get_id()

    key = None
    for attr in ("_pk", "pk", "id"):
        key = getattr(obj, attr, None)
        if key is not None:
            break
    return key


def _key(obj: t.Any) -> str:
    key = _extract_key(obj)
    if not key and str(key) != "0":
        return ""
    if isinstance(key, tuple):
        return JOINER.join(str(item) for item in key)
    return str(key)
