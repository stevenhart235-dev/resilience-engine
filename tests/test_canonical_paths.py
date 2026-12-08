from resilience_engine.canonical import DECIMALS, UNORDERED, normalize


def test_all_declared_unordered_paths() -> None:
    for path in UNORDERED:
        parts = tuple(path.split("."))
        assert normalize(["b", "a"], parts[-1], parts) == ["a", "b"]


def test_all_decimal_paths() -> None:
    for path in DECIMALS:
        parts = tuple(path.split("."))
        assert normalize("0.5000", parts[-1], parts) == "0.5"
        assert normalize("0.5001", parts[-1], parts) != "0.5"


def test_opaque_configuration_and_ordered_fields() -> None:
    config = {"probability": "0.5000", "all_of": ["b", "a"]}
    assert normalize(config, "configuration", ("spec", "components", "*", "configuration")) == config
    for path in ("spec.recovery_steps", "spec.patterns.*.verification"):
        parts = tuple(path.split("."))
        assert normalize(["b", "a"], parts[-1], parts) == ["b", "a"]
