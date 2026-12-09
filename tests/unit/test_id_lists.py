# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""IdLists: the whitelist and the blacklist of the media ids."""
from wildintel_zooniverse.shared.id_lists import IdLists


def test_the_lists_are_sets_however_it_is_made():
    lists = IdLists(include=[1, 2, 2], exclude=[3])  # type: ignore[arg-type]
    assert lists.include == frozenset({1, 2}) and lists.exclude == frozenset({3})
    assert isinstance(lists.include, frozenset) and isinstance(lists.exclude, frozenset)
    assert IdLists(include=[]).include == frozenset()  # an empty whitelist keeps nothing — it is not "no whitelist"
    assert IdLists().include is None


def test_a_whitelist_and_a_blacklist_decide_what_is_kept():
    assert IdLists.of([1, 2], [2]).keeps(1)
    assert not IdLists.of([1, 2], [2]).keeps(2)
    assert not IdLists.of([1, 2]).keeps(5)
    assert IdLists().keeps(5) and not IdLists().active
