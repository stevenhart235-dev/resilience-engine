"""Provider configuration applicability; never establishes business success."""
from typing import Any


def provider_findings(architecture: Any, catalog: Any) -> list[str]:
    profiles = {p["id"]: p for p in catalog["spec"]["profiles"]}
    evidence = {e["id"]: e for e in catalog["spec"]["evidence"]}
    findings = []
    for component in sorted(architecture["spec"]["components"], key=lambda c: c["id"]):
        if "profile" not in component:
            continue
        profile = profiles[component["profile"]]
        config = component.get("configuration", {})
        missing = []
        mismatch = []
        for req in profile["prerequisites"]:
            key = req["key"]
            if key not in config:
                missing.append(key)
            elif type(config[key]) is not type(req["equals"]) or config[key] != req["equals"]:
                mismatch.append(key)
        prefix = f"Provider {component['id']} ({profile['id']}): "
        if mismatch:
            findings.append(prefix + "not applicable; mismatched: " + ", ".join(sorted(mismatch)))
        elif missing:
            findings.append(prefix + "unknown; missing: " + ", ".join(sorted(missing)))
        elif profile["status"] != "validated" or not profile["evidence"] or not all(
            evidence[e]["provenance"] == "documented" for e in profile["evidence"]
        ):
            findings.append(prefix + "unverified profile")
        else:
            findings.append(prefix + "applicable under declared configuration; deployed state unverified")
            findings.append(prefix + f"redundancy={profile['redundancy']}; replication="
                            f"{profile['replication']['mode']}/{profile['replication']['scope']}/"
                            f"{profile['replication']['data']}; failover={profile['failover']['initiation']}; "
                            "no inferred business outcome, independence, capacity or switching")
            for limitation in profile["recovery_limitations"] + profile["application_requirements"]:
                findings.append(prefix + limitation)
            for key in sorted(profile["evidence"]):
                findings.append(prefix + f"documented evidence {key}: {evidence[key]['source']}")
    return findings
