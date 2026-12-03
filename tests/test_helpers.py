import re

import pytest

from jx import dom_id


class Post:
    def __init__(self, id=None):
        self.id = id


class UserProfile:
    def __init__(self, pk=None):
        self.pk = pk


class HTTPRequest:
    pass


class Record:
    """Has the three attributes, as a Peewee model with a custom key."""

    def __init__(self, _pk=None, pk=None, id=None):
        self._pk = _pk
        self.pk = pk
        self.id = id


class Secret:
    id = 7

    def __init__(self, key):
        self.key = key

    def to_key(self):
        return self.key


def test_strings_and_numbers():
    assert dom_id("row") == "row"
    assert dom_id("row", 3) == "row_3"
    assert dom_id("a", "b", "c") == "a_b_c"


def test_object_with_key():
    assert dom_id(Post(45)) == "post_45"
    assert dom_id(Post(45), "edit") == "post_45_edit"
    assert dom_id(Post(45), "edit", "special") == "post_45_edit_special"
    assert dom_id(UserProfile(2)) == "user_profile_2"
    assert dom_id(Post("abc")) == "post_abc"


def test_key_zero_is_a_key():
    assert dom_id(Post(0)) == "post_0"


def test_object_without_key():
    assert dom_id(Post()) == "new_post"
    assert dom_id(Post("")) == "new_post"
    assert dom_id(HTTPRequest()) == "new_http_request"
    assert dom_id(True) == "new_bool"


def test_key_attributes_order():
    assert dom_id(Record(_pk=1, pk=2, id=3)) == "record_1"
    assert dom_id(Record(pk=2, id=3)) == "record_2"
    assert dom_id(Record(id=3)) == "record_3"
    assert dom_id(Record()) == "new_record"


def test_composite_key():
    assert dom_id(Post((12, 36))) == "post_12_36"
    assert dom_id(Post(())) == "new_post"


def test_to_key_is_used_instead_of_the_attributes():
    assert dom_id(Secret("x9")) == "secret_x9"
    assert dom_id(Secret((1, 2))) == "secret_1_2"
    assert dom_id(Secret(None)) == "new_secret"
    assert dom_id(Secret(False)) == "new_secret"


def test_class():
    assert dom_id(Post) == "post"
    assert dom_id(Post, "custom") == "post_custom"
    assert dom_id(UserProfile) == "user_profile"
    assert dom_id(HTTPRequest) == "http_request"


def test_random():
    one = dom_id("input", "email", random=True)
    two = dom_id("input", "email", random=True)
    assert re.fullmatch(r"input_email_[0-9a-f]{12}", one)
    assert one != two


def test_random_without_parts():
    assert re.fullmatch(r"id_[0-9a-f]{12}", dom_id(random=True))


def test_no_parts_is_an_error():
    with pytest.raises(TypeError, match="at least one part"):
        dom_id()
