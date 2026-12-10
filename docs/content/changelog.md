---
title: CHANGELOG
---

## 1.1.0

**Released on: not yet**

- Added a `Catalog.get_source` method that returns the `jx` source code of a component.
- `attrs` can be used as `func(**attrs)` and `dict(attrs)` (names with underscores, `classes` for the classes), with `len` and `in`, and with the filters `attr`, `dictsort`, `urlencode` and `tojson`. It is not iterable: loop over `attrs.as_dict` or `attrs | dictsort`.
- Changed: an `attrs` without attributes is now false in `{% if attrs %}`.
- Fixed: an attribute with dashes forwarded with `attrs={{ attrs }}` (`data-id`) was not taken as the argument the component declares (`data_id`).
