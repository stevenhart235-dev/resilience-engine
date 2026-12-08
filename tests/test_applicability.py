import json
from pathlib import Path

from resilience_engine.applicability import provider_findings
from resilience_engine.contract_inputs import structurally_validate
from resilience_engine.semantic import evidence_check

CATALOG = json.loads((Path(__file__).parents[1] / "catalogs/azure.json").read_text())


def test_catalog():
    structurally_validate(CATALOG)
    evidence = evidence_check(CATALOG["spec"]["evidence"])
    profiles = CATALOG["spec"]["profiles"]
    assert len(profiles) == 15
    assert len({p["service"] for p in profiles}) == 6
    assert all(p["sla"] is None for p in profiles)
    assert all(set(p["evidence"]) <= set(evidence) for p in profiles)


def test_applicability():
    component = {"id": "bus", "profile": "bus-geo-dr", "configuration": {
        "tier": "Premium", "geo-mode": "bus-geo-dr"}}
    arch = {"spec": {"components": [component]}}
    result = " ".join(provider_findings(arch, CATALOG))
    assert "applicable under declared configuration" in result
    assert "metadata-only/cross-region/metadata" in result
    assert "Messages are not replicated" in result
    assert "https://learn.microsoft.com/" in result
    component["configuration"]["tier"] = "Standard"
    assert "not applicable" in provider_findings(arch, CATALOG)[0]
    component["configuration"] = {}
    assert "unknown; missing" in provider_findings(arch, CATALOG)[0]
    component["profile"] = "dns-shared-unknown"
    assert "unverified profile" in provider_findings(arch, CATALOG)[0]
