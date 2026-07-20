import pytest

from bot.santa import assign, NotEnoughParticipants


def test_nobody_gets_themselves():
    people = list(range(2, 12))
    pairs = assign(people)
    for giver, receiver in pairs.items():
        assert giver != receiver


def test_everyone_gives_and_receives_exactly_once():
    people = ["Аня", "Боря", "Вера", "Гоша"]
    pairs = assign(people)
    assert sorted(pairs) == sorted(people)              # each gives once
    assert sorted(pairs.values()) == sorted(people)     # each receives once


def test_two_participants():
    assert assign(["a", "b"]) == {"a": "b", "b": "a"}


def test_raises_with_fewer_than_two():
    with pytest.raises(NotEnoughParticipants):
        assign(["solo"])
