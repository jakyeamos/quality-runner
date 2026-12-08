"""Compatibility oracles for shared scanner boundaries, independent of typing."""

import json
from collections import UserDict

import pytest

from quality_runner.collection_types import (
    is_object_dict,
    is_object_list,
    is_object_mapping,
    object_values,
)
from quality_runner.json_types import json_array, json_object, json_values


class Dictionary(dict):
    pass


class Array(list):
    pass


@pytest.mark.parametrize(
    "value",
    [
        {1: "mixed", "key": None},
        Dictionary(a=1),
        [],
        Array([1]),
        (),
        UserDict(a=1),
        None,
        1,
        "text",
    ],
)
def test_container_guards_preserve_builtin_checks(value):
    from collections.abc import Mapping

    assert is_object_dict(value) == isinstance(value, dict)
    assert is_object_list(value) == isinstance(value, list)
    assert is_object_mapping(value) == isinstance(value, Mapping)


@pytest.mark.parametrize(
    "encoded", ["null", "true", "1", "1.5", '"text"', "[]", "[1, null, {}]", '{"a": 1}']
)
def test_json_operations_preserve_decoder_semantics(encoded):
    value = json.loads(encoded)
    try:
        expected = list(value)
    except TypeError as error:
        with pytest.raises(TypeError) as actual:
            list(json_values(value))
        assert str(actual.value) == str(error)
    else:
        assert list(json_values(value)) == expected

    try:
        expected = value.get("a")
    except AttributeError as error:
        with pytest.raises(AttributeError) as actual:
            json_object(value)
        assert str(actual.value) == str(error)
    else:
        assert json_object(value) is value
        assert json_object(value).get("a") == expected

    reference = json.loads(encoded)
    try:
        reference.append("added")
    except AttributeError as error:
        with pytest.raises(AttributeError) as actual:
            json_array(value)
        assert str(actual.value) == str(error)
    else:
        assert json_array(value) is value
        json_array(value).append("added")
        assert value == reference


class IndexedSequence:
    def __getitem__(self, index):
        return ("first", "second")[index]


@pytest.mark.parametrize(
    "factory",
    [
        IndexedSequence,
        lambda: iter([1, 2]),
        lambda: {1: "a"},
        lambda: (1, 2),
        lambda: "text",
        lambda: None,
        lambda: 2,
    ],
)
def test_object_iteration_preserves_sequence_protocol(factory):
    try:
        expected = list(factory())
    except TypeError as error:
        with pytest.raises(TypeError) as actual:
            list(object_values(factory()))
        assert str(actual.value) == str(error)
    else:
        assert list(object_values(factory())) == expected
