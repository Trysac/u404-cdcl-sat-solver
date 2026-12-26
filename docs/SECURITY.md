# Security notes

## Threat model

This utility is a pure-Python library intended for computational tasks. The following limits define our security boundary:

- **Resource Exhaustion**: `parse_dimacs` defaults to a `max_bytes` limit (10MB) to prevent OOM errors when processing untrusted DIMACS input strings.
- **Proof file**: `solve()` writes to `proof_path` exactly as given and replaces an existing file. Do not pass a path that comes from an untrusted source.
- **Unsafe Input**: `parse_dimacs` raises `SolverError` for malformed input, and the solver rejects `0` as a literal.

## Not defended

- **Side-channel attacks**: This implementation is not constant-time and is susceptible to side-channel timing analysis.
- **Untrusted code execution**: While the solver does not use `eval` or `exec`, it is a library; users are responsible for the data they pass into the solver.
