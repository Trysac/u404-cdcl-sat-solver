# Testing

## Test structure

Tests are located in the `tests/` directory, mirroring the source structure:

- `tests/oracle/test_incremental_brute_force.py`: Compares both solvers with brute force over 2000 random sequences of clauses and calls, including models, cores and proofs.
- `tests/dimacs/`: Covers `parse_dimacs` (valid and malformed inputs), `dump_dimacs`, and `verify_model` logic.
- `tests/test_cdcl_engine.py`: Covers the `Solver` lifecycle: clause addition, propagation, backtracking, conflict analysis, and solving phases with assumptions.

## Coverage

Tests exercise both successful paths and expected `SolverError` raises. All logic within `Solver` (e.g., luby sequence generation, clause addition, back-propagation) is covered by unit tests. There are no benchmarks or performance-dependent tests.
