# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Conformance CI now uses the real SATLIB uf/uuf benchmarks and a source-built drat-trim, with sha256 pinning that fails closed and an explicit offline fallback outside CI.
- Add SATLIB (`uf20`..`uf100`, `uuf50`..`uuf100`), `drat-trim` proof verification, and 2000-instance PySAT oracle conformance suite (`tests/conformance/`, `ci/conformance-setup.sh`).
- Add brute-force truth-table oracle verification over 300 seeded 3-SAT instances, Hypothesis property tests, and PySAT cross-validation.
- Add `cdcl_sat_solver` facade exporting `Solver`, `parse_dimacs`, `dump_dimacs`, `verify_model`, and `satpy` CLI entry point.
- Add CDCL SAT solver engine with 2-watched-literals, 1-UIP conflict analysis, Luby restarts, VSIDS heuristic, and assumption core extraction.
- Add cdcl_proof module providing DRAT proof logging and Reverse Unit Propagation verification.
- Initial project structure from the factory utility template.

### Fixed

- `solve` could answer `SAT` with a model that broke an assumption when every clause was a tautology.
- Clauses added after a call to `solve` could be missed, which gave wrong answers in later calls.
- `assumptions_core` could leave out assumptions that the conflict needs.
- Under assumptions, the proof claimed that the formula itself was unsatisfiable. It now proves the negated core.
- Proofs of later calls include the clauses learned earlier, so they can be checked on their own.
- `parse_dimacs` accepts the `%` line that ends SATLIB files.
- `verify_rup_proof` rejected valid proofs of formulas with repeated literals.
- The README imported modules that the installed package does not contain.
