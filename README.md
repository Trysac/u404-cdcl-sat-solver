# cdcl-sat-solver

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Pure-Python CDCL SAT solver featuring two-watched-literals, 1-UIP learning, Luby restarts, and assumption support. This utility provides both a parsing/serialization layer for the DIMACS CNF format and a pure-Python solving engine.

## Problem

Developers working with SAT problems often require a portable, dependency-free reference implementation to verify models or perform quick feasibility checks. Existing solvers typically rely on C extensions or complex build chains, making them difficult to embed in lightweight Python environments. This utility solves this by providing a pure-Python implementation suitable for testing, education, and small-scale problem solving without binary dependencies.

## Installation

Not published to PyPI. Install it from GitHub:

```sh
pip install "git+https://github.com/Trysac/u404-cdcl-sat-solver"
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```python
from cdcl_sat_solver import Solver, parse_dimacs, verify_model

num_vars, clauses = parse_dimacs("p cnf 3 2\n1 -2 0\n2 3 0\n")
solver = Solver(num_vars=num_vars)
for clause in clauses:
    solver.add_clause(clause)
result = solver.solve()
assert result.status == "SAT" and result.model is not None
assert verify_model(clauses, result.model)
```

## API Summary

- `cdcl_sat_solver.parse_dimacs(text: str, max_bytes: int = 10_000_000)`: Parses CNF strings; raises `SolverError` for malformed input or size limit breaches.
- `cdcl_sat_solver.dump_dimacs(num_vars: int, clauses: list[list[int]])`: Serializes formula to DIMACS.
- `cdcl_sat_solver.Solver`: Core solver class. Features: `add_clause()`, `solve(assumptions=..., proof_path=...)`. Both can be called repeatedly.
- `cdcl_sat_solver.verify_rup_proof(clauses, proof_path)`: Checks a proof written by `solve`.

When `solve` answers `UNSAT` under assumptions, `assumptions_core` holds a subset of them that is already
enough for the conflict; it is not always the smallest one. The proof then ends with the negated core,
because the formula alone may have a model. Without assumptions it ends with the empty clause (`0`).

The `cdcl_engine`, `cdcl_dimacs` and `cdcl_proof` folders in `src/` are not part of the installed package.

### Why not PySAT?

PySAT provides robust C/C++ bindings for state-of-the-art solvers (like Glucose or Minisat) and is the standard for benchmarks. This utility is a pure-Python educational reference implementation; it is optimized for portability and transparency rather than raw competitive performance.

See [Security](docs/SECURITY.md) for vulnerability reporting guidelines.
