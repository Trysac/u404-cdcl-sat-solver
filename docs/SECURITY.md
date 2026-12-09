# Security notes

## Threat model

This utility is a pure-Python library intended for computational tasks. The following limits define our security boundary:

- **Resource Exhaustion**: `parse_dimacs` defaults to a `max_bytes` limit (10MB) to prevent OOM errors when processing untrusted DIMACS input strings.
- **Path Traversal**: `solve()` with `proof_path` includes `_validate_proof_path` which strictly prohibits `..` components to prevent unauthorized file writes.
- **Unsafe Input**: The solver performs strict integer validation on all clauses and literals. Malformed input raises `SolverError` immediately rather than attempting partial parsing.

## Not defended

- **Side-channel attacks**: This implementation is not constant-time and is susceptible to side-channel timing analysis.
- **Untrusted code execution**: While the solver does not use `eval` or `exec`, it is a library; users are responsible for the data they pass into the solver.
