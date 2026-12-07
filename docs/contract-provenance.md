# S1.4B draft contract provenance and limitations

The authoritative review snapshot preceding repository creation was the isolated `resilience-s1.4b-closure.zip` package (S1.4B conditional-exit decision). It contained seven JSON schemas, representative commerce Azure and AWS configurations, an analytical vector fixture, report sample, a review-only `contract_validation.py`, and a test suite that reported **57 passed, 1 skipped** in that isolated environment. Its full archive remains retained as a conversation artifact, not automatically imported as a GitHub commit.

The initial S1.5 repository schemas are **restructured draft copies of the approved contract concepts**, not byte-identical copies or a claim of complete S1.4B implementation. No current GitHub test result should be conflated with the earlier isolated run. Maintain a gap review in S1.6 before declaring schema parity or freeze. In particular, objective-specific conditional rules, recovery evidence matching, exact result fractions/rounding, semantic identity/reference validation, catalog-entry acceptance, schema-aware fingerprints and parser hardening need migration/verification.

S1.4A approved: JSON Schema Draft 2020-12, jsonschema, strict parsing, decimal-string probability values, stable component identities, bounded ref/all_of/any_of, exact rational arithmetic when implemented, outward bounds, independent capability state and objective result, deterministic reporting with separate execution metadata, version compatibility, Azure/AWS fixtures and mathematical/property reference cases.

S1.4B closure remained **HOLD for unconditional contract completion**; the user approved a **conditional GO for repository initialization**, not reliability evaluation or an assertion of production-ready contracts. No MVP acceptance criterion was waived. Do not erase the distinction between the original review package and the repository baseline.

The provider examples in `tests/fixtures` are illustrative synthetic input, not verified provider configurations or contractual uptime commitments.
