# cdcl-sat-solver

[![PyPI version](https://img.shields.io/pypi/v/trysac-cdcl-sat-solver)](https://pypi.org/project/trysac-cdcl-sat-solver/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-cdcl-sat-solver)](LICENSE)
[![CI](https://github.com/Trysac/u404-cdcl-sat-solver/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u404-cdcl-sat-solver/actions/workflows/ci.yml)

Pure-Python CDCL SAT solver with two-watched-literals, 1-UIP learning, DRAT proofs, and assumptions.

## Problem

Python code that needs to answer a boolean satisfiability question (configuration checks,
scheduling constraints, puzzle or test-case generation) usually has to bind a native solver such
as MiniSat or CaDiCaL, which brings a compiler toolchain and platform wheels along. This package
is a dependency-free CDCL solver you can import directly: it reads DIMACS CNF, solves under
assumptions, and writes a DRAT proof for UNSAT answers so the result can be checked
independently. It targets small and medium instances where an auditable pure-Python
implementation matters more than raw speed.

## Install

```sh
pip install trysac-cdcl-sat-solver
# or
uv add trysac-cdcl-sat-solver
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```python
from cdcl_sat_solver import Solver, parse_dimacs, verify_model, verify_rup_proof

# (x1 or x2) and (not x1 or x3) and (not x2 or not x3)
num_vars, clauses = parse_dimacs("p cnf 3 3\n1 2 0\n-1 3 0\n-2 -3 0\n")

solver = Solver(num_vars)
for clause in clauses:
    solver.add_clause(clause)

result = solver.solve()
print(result.status)  # SAT
print(verify_model(clauses, result.model))  # True

# Assumptions are temporary unit literals: x1 and x2 cannot both hold here.
print(solver.solve(assumptions=[1, 2]).status)  # UNSAT

# An unsatisfiable formula, with a DRAT proof checked by reverse unit propagation.
unsat = [[1, 2], [1, -2], [-1, 2], [-1, -2]]
proof_solver = Solver(2)
for clause in unsat:
    proof_solver.add_clause(clause)
print(proof_solver.solve(proof_path="proof.drat").status)  # UNSAT
print(verify_rup_proof(unsat, "proof.drat"))  # True
```

For DIMACS files on disk, run `python -m cdcl_sat_solver formula.cnf --proof proof.drat` (see `--help`).

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
