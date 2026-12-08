import json
from pathlib import Path

import pytest

from resilience_engine.boolean import DependencyEvaluator, Truth
from resilience_engine.semantic import validate_bundle

FIXTURES = Path(__file__).parent / "fixtures"
T, F, U = Truth.TRUE, Truth.FALSE, Truth.UNKNOWN


def test_snapshot_isolation() -> None:
    components = {"a": {"requires": {"ref": "db"}}, "db": {}, "other": {}}
    states = {"a": T, "db": T, "other": F}
    old = DependencyEvaluator(components, states)
    components["a"]["requires"]["ref"] = "other"
    states["db"] = F
    fresh = DependencyEvaluator(components, states)
    assert old.component("a") is T
    assert fresh.component("a") is F
    assert old.component("a") is T


def test_memoization_and_failed_resolution_cleanup() -> None:
    class CountingEvaluator(DependencyEvaluator):
        calls = 0

        def component(self, identity: str) -> Truth:
            if identity == "db" and identity not in self._cache:
                self.calls += 1
            return super().component(identity)

    engine = CountingEvaluator({"a": {"requires": {"ref": "db"}},
                                "b": {"requires": {"ref": "db"}}, "db": {}},
                               {"a": T, "b": T, "db": U})
    assert engine.expression({"any_of": [{"ref": "a"}, {"ref": "b"}]}) is U
    assert engine.component("b") is U
    assert engine.calls == 1
    broken = DependencyEvaluator({"a": {"requires": {"ref": "missing"}}}, {})
    for _ in range(2):
        with pytest.raises(ValueError, match="unresolved"):
            broken.component("a")


@pytest.mark.parametrize("provider", ["azure", "aws"])
def test_validated_contract_nested_dependencies(provider: str) -> None:
    docs = [json.loads((FIXTURES / f"{name}.json").read_text()) for name in
            ("application", "objectives", f"{provider}-architecture",
             f"{provider}-scenario", f"{provider}-catalog")]
    validate_bundle(*docs)
    spec = docs[2]["spec"]
    components = {x["id"]: x for x in spec["components"]}
    binding = next(x for x in spec["bindings"] if x["capability"] == "browse")
    states = dict.fromkeys(components, T)
    states["database"] = U
    assert DependencyEvaluator(components, states).expression(binding["required"]) is U
    states["database"] = F
    assert DependencyEvaluator(components, states).expression(binding["required"]) is F


def test_alternative_is_only_logical_sufficiency() -> None:
    engine = DependencyEvaluator({"a": {}, "b": {}}, {"a": T, "b": F})
    assert engine.expression({"any_of": [{"ref": "a"}, {"ref": "b"}]}) is T
    # Explicit capacity and switching prerequisites remain unknown.
    engine = DependencyEvaluator({"a": {}, "b": {}, "capacity": {}, "switch": {}},
                                 {"a": T, "b": F})
    assert engine.expression({"all_of": [
        {"any_of": [{"ref": "a"}, {"ref": "b"}]},
        {"ref": "capacity"}, {"ref": "switch"}]}) is U
