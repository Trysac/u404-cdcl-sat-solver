# Project record

## Objective

Provide a high-quality, pure-Python implementation of a Conflict-Driven Clause Learning (CDCL) SAT solver that is dependency-free, easy to read, and sufficient for small-to-medium verification tasks.

## Scope

- DIMACS CNF parsing and serialization (`cdcl_dimacs`).
- CDCL solving logic including 2WL, 1-UIP, and Luby restarts (`cdcl_engine`).
- Model verification for SAT results.
- Proof output logging support (`proof_path`).

## Out-of-scope

- C/C++ native extensions for performance.
- Heuristics or features exceeding the 1-UIP / 2WL scope (e.g., complex clause database reduction strategies).
- Support for formats other than DIMACS CNF.

## Factory run cdcl-sat-solver-conformance (measured from API usage)

| Date (UTC) | Phase | Model | Batch | Input | Output | Cache write | Cache read | Cost (USD) |
|---|---|---|---|---|---|---|---|---|
| 2026-12-09 | generation | google/gemini-4-argon | yes | 9373 | 9667 | 0 | 0 | 0.2308 |
| 2026-12-09 | fix-1 | google/gemini-3.8-flash | no | 193484 | 1259 | 0 | 367107 | 0.1774 |
| 2026-12-09 | audit | google/gemini-3.8-flash | no | 244556 | 476 | 0 | 342299 | 0.2109 |
| 2026-12-09 | docs | google/gemini-3.1-flash-lite | no | 155819 | 1287 | 0 | 0 | 0.0409 |

Total: $0.6600. Prices: vertex line, as measured by its adapter. Providers serve the current version of each model id, so the date tells which version answered; versions, launch stages and price sources per line are in the factory's model register (docs/MODELS.md).
