# cdcl-sat-solver

[![License: MIT](https://img.shields.io/pypi/l/cdcl-sat-solver)](LICENSE)

Pure-Python CDCL SAT solver featuring two-watched-literals, 1-UIP learning, Luby restarts, and assumption support. This utility provides both a parsing/serialization layer for the DIMACS CNF format and a high-performance, pure-Python solving engine.

## Problem

Developers working with SAT problems often require a portable, dependency-free reference implementation to verify models or perform quick feasibility checks. Existing solvers typically rely on C extensions or complex build chains, making them difficult to embed in lightweight Python environments. This utility solves this by providing a pure-Python implementation suitable for testing, education, and small-scale problem solving without binary dependencies.

## Installation

```sh
pip install cdcl-sat-solver
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```python
from cdcl_dimacs import parse_dimacs
from cdcl_engine import Solver, verify_model

num_vars, clauses = parse_dimacs("p cnf 3 2\n1 -2 0\n2 3 0\n")
solver = Solver(num_vars=num_vars)
for clause in clauses:
    solver.add_clause(clause)
result = solver.solve()
assert result.status == "SAT" and result.model is not None
assert verify_model(clauses, result.model)
```

## API Summary

- `cdcl_dimacs.parse_dimacs(text: str, max_bytes: int = 10_000_000)`: Parses CNF strings; raises `SolverError` for malformed input or size limit breaches.
- `cdcl_dimacs.dump_dimacs(num_vars: int, clauses: list[list[int]])`: Serializes formula to DIMACS.
- `cdcl_engine.Solver`: Core solver class. Features: `add_clause()`, `solve(assumptions=...)`.

### Why not PySAT?

PySAT provides robust C/C++ bindings for state-of-the-art solvers (like Glucose or Minisat) and is the standard for benchmarks. This utility is a pure-Python educational reference implementation; it is optimized for portability and transparency rather than raw competitive performance.

See [Security](docs/SECURITY.md) for vulnerability reporting guidelines.
