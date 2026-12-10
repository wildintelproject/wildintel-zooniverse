# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""The extractor reads the choices from the annotations' structure — what is in an answer cannot cut it short."""
import pytest

from wildintel_zooniverse.modules.classifications.application.use_cases import _address_of
from wildintel_zooniverse.modules.classifications.domain.extractor import AnnotationsExtractor
from wildintel_zooniverse.modules.classifications.domain.models import ClassificationInfo
from wildintel_zooniverse.modules.zooniverse.domain.errors import ZooniverseNetworkFailed


def _classification(answers_of: dict[str, dict] | list, sid: int = 1, user: str = "u") -> ClassificationInfo:
    choices = [{"choice": c, "answers": a, "filters": {}} for c, a in answers_of.items()] if isinstance(answers_of, dict) else answers_of
    return ClassificationInfo(
        classification_id=1, user_name=user, user_id=None, created_at=None, subject_name="x", retired=None,
        retirement_reason=None, sid=sid, annotations=[{"task": "T0", "task_label": "What?", "value": choices}],
    )


def test_the_choices_come_with_their_answers_in_order():
    found = AnnotationsExtractor.extract_matches(_classification({"COW": {"HOWMANY": "2"}, "BIRD": {"HOWMANY": "1150"}}).annotations)
    assert found == [("COW", {"HOWMANY": "2"}), ("BIRD", {"HOWMANY": "1150"})]


@pytest.mark.parametrize("answers", [
    {"HOWMANY": "1", "NOTE": "a}b"},
    {"HOWMANY": "1", "NOTE": "{not a dict}"},
    {"HOWMANY": "1", "DEEP": {"x": {"y": "z"}}},
    {"HOWMANY": "it's a \"quoted\" one"},
])
def test_an_answer_with_braces_or_nested_values_is_read_whole(answers):
    extractor = AnnotationsExtractor({"COW": "cow"})
    assert extractor.run([_classification({"COW": answers})]) == [(1, 1, [("cow", answers)])]


def test_a_choice_without_answers_has_none_and_does_not_borrow_the_next_ones():
    annotations = [{"choice": "NOANIMAL"}, {"choice": "COW", "answers": {"HOWMANY": "1"}}]
    assert AnnotationsExtractor.extract_matches([{"value": annotations}]) == [("NOANIMAL", {}), ("COW", {"HOWMANY": "1"})]


def test_what_has_no_choices_gives_none():
    assert AnnotationsExtractor.extract_matches([]) == []
    assert AnnotationsExtractor.extract_matches([{"task": "T1", "value": "free text with 'choice': 'x'"}]) == []
    assert AnnotationsExtractor.extract_matches(None) == []


def test_an_export_that_has_a_file_but_no_address_asks_to_try_again():
    assert _address_of({"url": "https://zoo.example/x.csv"}) == "https://zoo.example/x.csv"  # type: ignore[arg-type]
    with pytest.raises(ZooniverseNetworkFailed, match="gave no address"):
        _address_of({"url": None})  # type: ignore[arg-type]
    with pytest.raises(ZooniverseNetworkFailed):
        _address_of({"url": ""})  # type: ignore[arg-type]
