"""The `attrs` object of the components: its methods, one by one."""
import pytest

from jx import attrs as attrs_module
from jx.attrs import Attrs, check_name


def test_as_dict_str_and_repr():
    attrs = Attrs({"class": "a", "id": "x", "hidden": True})
    assert attrs.as_dict == {"class": "a", "id": "x", "hidden": True}
    assert str(attrs) == str(attrs.as_dict)
    assert repr(attrs) == f"Attrs({attrs.as_dict!r})"


def test_getitem_get_and_delitem():
    attrs = Attrs({"class": "a b", "data_id": 1, "hidden": True})
    assert attrs["class"] == "a b"
    assert attrs["classes"] == "a b"
    assert attrs["data_id"] == 1
    assert attrs.get("hidden") is True
    assert attrs.get("nope", "default") == "default"

    del attrs["hidden"]
    del attrs["data-id"]
    del attrs["class"]
    assert attrs.as_dict == {}


def test_set():
    attrs = Attrs({"id": "x", "hidden": True})
    attrs.set(id=None, hidden=False, classes="a", disabled=True, data_n=2)
    assert attrs.as_dict == {"class": "a", "data-n": 2, "disabled": True}


def test_setdefault():
    attrs = Attrs({"id": "x", "class": "a", "hidden": True})
    attrs.setdefault(id="y", classes="b", hidden=True, title=None, open=True, lang="es")
    assert attrs.as_dict == {"class": "a", "id": "x", "lang": "es", "hidden": True, "open": True}

    attrs = Attrs()
    attrs.setdefault(classes="b")
    assert attrs.classes == "b"


def test_classes():
    attrs = Attrs({"class": "a"})
    attrs.add_class("b c", "a")
    attrs.prepend_class("z", "b")
    attrs.remove_class("c")
    assert attrs.classes == "z a b"


def test_render():
    attrs = Attrs({"id": "x", "class": "a", "hidden": True})
    html = attrs.render(classes="first", id=None, hidden=False, open=True, title="t")
    assert html == 'class="first a" title="t" open'
    # render() doesn't change the attrs
    assert attrs.as_dict == {"class": "a", "id": "x", "hidden": True}


def test_render_only_properties_or_nothing():
    assert Attrs({"hidden": True}).render() == "hidden"
    assert Attrs().render() == ""
    assert Attrs({"x": None}).render(classes="") == ""


def test_repeated_classes_count_once():
    attrs = Attrs({"class": "a a", "classes": "b a"})
    assert attrs.classes == "a b"
    assert attrs.render(classes="b") == 'class="a b"'


def test_valid_names_kept_up_to_a_limit(monkeypatch):
    monkeypatch.setattr(attrs_module, "_VALID_NAMES", set())
    monkeypatch.setattr(attrs_module, "MAX_VALID_NAMES", 1)
    assert check_name("a") == "a"
    assert check_name("a") == "a"  # known
    assert check_name("b") == "b"
    assert attrs_module._VALID_NAMES == {"a"}
    with pytest.raises(ValueError):
        check_name("c d")


def test_len_and_in():
    attrs = Attrs({"id": "x", "class": "a b", "data-id": 3, "hidden": True})
    assert len(attrs) == 4
    for name in ("id", "class", "classes", "data-id", "data_id", "hidden"):
        assert name in attrs
    for name in ("title", "get", "keys", 0, None):
        assert name not in attrs

    empty = Attrs()
    assert len(empty) == 0
    assert not empty
    assert "class" not in empty
    assert len(Attrs({"class": "a"})) == 1


def test_is_not_iterable():
    """Its names are the ones of `keys()` or the ones of `as_dict`: it has
    to be said which."""
    attrs = Attrs({"id": "x"})
    with pytest.raises(TypeError, match="'Attrs' object is not iterable"):
        list(attrs)
    with pytest.raises(TypeError, match="'Attrs' object is not iterable"):
        for _ in attrs:
            pass
    with pytest.raises(TypeError, match="'Attrs' object is not reversible"):
        reversed(attrs)
    with pytest.raises(TypeError, match="the name of an attribute is a string, not 0"):
        attrs[0]
    assert dict(attrs) == {"id": "x"}


def test_unpack_as_keyword_arguments():
    def func(data_id, classes="", hidden=False, **kw):
        return data_id, classes, hidden, kw

    attrs = Attrs({"data-id": 3, "class": "a b", "hidden": True, "title": "hi"})

    assert attrs.keys() == ["data_id", "title", "classes", "hidden"]
    assert func(**attrs) == (3, "a b", True, {"title": "hi"})
    assert Attrs().keys() == []
    assert Attrs(dict(**attrs)).as_dict == attrs.as_dict
