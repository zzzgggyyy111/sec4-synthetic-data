"""Public tests for the synthetic data package."""

from __future__ import annotations

import pytest

from synth import (
    check_nearest,
    distance,
    generate,
    parse_config,
    synth_batch,
)

CONFIG = {
    "fields": ["age", "spend"],
    "seed": 20261119,
    "threshold": 0.5,
    "originals": [
        {"age": 20.0, "spend": 10.0},
        {"age": 60.0, "spend": 90.0},
    ],
}

NO_THRESHOLD = {
    "fields": ["age", "spend"],
    "seed": 20261119,
    "originals": [
        {"age": 20.0, "spend": 10.0},
    ],
}


def test_parse_config_normalizes_and_requires_threshold() -> None:
    parsed = parse_config(CONFIG)
    assert parsed["fields"] == ["age", "spend"]
    assert parsed["seed"] == 20261119
    assert parsed["threshold"] == 0.5
    assert parsed["originals"] == CONFIG["originals"]

    with pytest.raises(ValueError):
        parse_config(NO_THRESHOLD)


def test_generate_returns_reproducible_records() -> None:
    first = generate(CONFIG, CONFIG["seed"], 3)
    second = generate(CONFIG, CONFIG["seed"], 3)

    assert len(first) == 3
    assert first == second
    for record in first:
        assert set(CONFIG["fields"]).issubset(record)
        for original in CONFIG["originals"]:
            assert any(record[field] != original[field] for field in CONFIG["fields"])


def test_distance_uses_field_values() -> None:
    left = {"age": 20.0, "spend": 10.0}
    right = {"age": 30.0, "spend": 30.0}

    assert distance(left, right, ["age", "spend"]) == 15.0
    assert distance(left, right, ["age"]) == 10.0

    with pytest.raises(ValueError):
        distance(left, right, [])


def test_check_nearest_rejects_a_real_record() -> None:
    original = {"age": 20.0, "spend": 10.0}
    far = {"age": 200.0, "spend": 100.0}

    assert check_nearest(dict(original), [original], 0.5) is False
    assert check_nearest(far, [original], 0.5) is True


def test_batches_do_not_share_generator_state() -> None:
    short_first = synth_batch([2, 3], CONFIG)
    long_first = synth_batch([5, 3], CONFIG)

    assert len(short_first["batches"]) == 2
    assert len(short_first["batches"][0]) == 2
    assert len(short_first["batches"][1]) == 3
    assert short_first["batches"][1] == long_first["batches"][1]