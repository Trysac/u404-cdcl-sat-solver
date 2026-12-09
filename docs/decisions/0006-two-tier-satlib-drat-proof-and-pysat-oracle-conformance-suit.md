# Two-Tier SATLIB, DRAT Proof, and PySAT Oracle Conformance Suite

Status: accepted (generated, pending human review)

## Context

We must verify that the pure-Python CDCL SAT solver achieves 100% verdict accuracy across SATLIB benchmark families (uf20, uf50, uf75, uf100, uuf50, uuf75, uuf100), emits UNSAT proofs accepted by both our internal RUP checker and drat-trim, and agrees with the PySAT reference oracle across 2000 random 3-SAT instances without slowing down local development gates.

## Decision

Separate the conformance suite into a fast deterministic local tier (testing representative SATLIB families with eval-harness-mini, RUP verification, property tests with Hypothesis, and 2000 seeded random 3-SAT instances against PySAT with Wilson confidence intervals from ab-significance) and a @pytest.mark.conformance CI tier provisioned by ci/conformance-setup.sh with SHA-256 verification and drat-trim checking.

## Consequences

Local quality gates run deterministically in seconds while exercising all public solver, DIMACS, proof, and CLI interfaces; CI runs the full @pytest.mark.conformance suite with drat-trim and SATLIB benchmark directories, skipping cleanly when external artifacts have not been provisioned locally.
