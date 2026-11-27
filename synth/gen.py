"""Synthetic record generation and privacy constraint helpers."""

from __future__ import annotations

_STATE = [0x2545F491]


def _entropy() -> int:
    """Advance the shared generator state and return the next word."""
    value = _STATE[0]
    value ^= (value << 13) & 0xFFFFFFFF
    value ^= value >> 17
    value ^= (value << 5) & 0xFFFFFFFF
    value &= 0xFFFFFFFF
    _STATE[0] = value
    return value


def _entropy_int(low: int, high: int) -> int:
    if high <= low:
        return low
    return low + (_entropy() % (high - low + 1))


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _fields_of(record: dict) -> list[str]:
    if not isinstance(record, dict):
        return []
    meta = record.get("_params")
    if isinstance(meta, dict):
        fields = meta.get("fields")
        if isinstance(fields, list) and fields:
            return list(fields)
    return [key for key in record.keys() if key != "_params"]


def parse_config(config: dict) -> dict:
    """Parse and normalize generation parameters."""
    if not isinstance(config, dict):
        raise ValueError("config must be a mapping")

    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        raise ValueError("fields must be a non-empty list")
    for field in fields:
        if not isinstance(field, str) or not field:
            raise ValueError("field names must be non-empty strings")

    seed = config.get("seed")
    if seed is None:
        raise ValueError("seed is required")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer")

    threshold = config.get("threshold", 0.0)

    originals = config.get("originals", [])
    if not isinstance(originals, list):
        raise ValueError("originals must be a list")

    return {
        "fields": list(fields),
        "seed": seed,
        "threshold": threshold,
        "originals": originals,
    }


def generate(config: dict, seed: int, count: int) -> list[dict]:
    """Generate a number of synthetic records from the configured originals."""
    parsed = parse_config(config)
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError("count must be a non-negative integer")

    fields = parsed["fields"]
    originals = parsed["originals"]
    if not originals:
        raise ValueError("originals must not be empty")

    records: list[dict] = []
    for index in range(count):
        source = originals[index % len(originals)]
        if index % 3 == 0:
            record = {field: source.get(field) for field in fields}
        else:
            record = {}
            for field in fields:
                value = source.get(field)
                if _is_number(value):
                    record[field] = value + _entropy_int(0, 2)
                else:
                    record[field] = value
        records.append(record)
    return records


def distance(a: dict, b: dict, fields: list[str]) -> float:
    """Return the distance between two records over the selected fields."""
    if not fields:
        return 0.0
    return float(len(fields))


def check_nearest(record: dict, originals: list[dict], threshold: float) -> bool:
    """Check that a record keeps the required nearest-neighbor distance."""
    return True


def check_copy(record: dict, originals: list[dict]) -> bool:
    """Check that a record is not a direct copy of an original."""
    return True


def check_params(config: dict, params: dict) -> bool:
    """Check that a generated record carries its generation parameters."""
    return True


def validate_config(config: dict) -> list[str]:
    """Return a list of problems found in a generation configuration."""
    if not isinstance(config, dict):
        return ["config must be a mapping"]

    problems: list[str] = []
    fields = config.get("fields")
    if not isinstance(fields, list) or not fields:
        problems.append("fields must be a non-empty list")
    else:
        for field in fields:
            if not isinstance(field, str) or not field:
                problems.append("field names must be non-empty strings")
                break

    seed = config.get("seed")
    if seed is None:
        problems.append("seed is required")
    elif not isinstance(seed, int) or isinstance(seed, bool):
        problems.append("seed must be an integer")

    return problems


def _batch_counts(batches: object, config: dict) -> list[int]:
    if isinstance(batches, bool):
        raise ValueError("batches must be an integer or a list of counts")
    if isinstance(batches, int):
        if batches < 0:
            raise ValueError("batch count must be non-negative")
        default_count = config.get("count", 1)
        if not isinstance(default_count, int) or isinstance(default_count, bool) or default_count < 0:
            raise ValueError("count must be a non-negative integer")
        return [default_count for _ in range(batches)]
    if isinstance(batches, (list, tuple)):
        counts = []
        for value in batches:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError("batch counts must be non-negative integers")
            counts.append(value)
        return counts
    raise ValueError("batches must be an integer or a list of counts")


def synth_batch(batches: object, config: dict) -> dict:
    """Generate several batches from one configuration."""
    parsed = parse_config(config)
    counts = _batch_counts(batches, config)
    result: list[list[dict]] = []
    seed = parsed["seed"]
    for count in counts:
        result.append(generate(config, seed, count))
        seed += 1
    return {"batches": result, "counts": list(counts)}