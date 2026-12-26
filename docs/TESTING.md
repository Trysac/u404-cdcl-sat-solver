# Testing

## Test structure

Tests are located in the `tests/` directory, mirroring the source structure:

- `tests/oracle/test_incremental_brute_force.py`: Compares both solvers with brute force over 2000 random sequences of clauses and calls, including models, cores and proofs.
- `tests/dimacs/`: Covers `parse_dimacs` (valid and malformed inputs), `dump_dimacs`, and `verify_model` logic.
- `tests/test_cdcl_engine.py`: Covers the `Solver` lifecycle: clause addition, propagation, backtracking, conflict analysis, and solving phases with assumptions.
- `tests/conformance/`: CI conformance tests (marked `conformance`).

## Coverage

Tests exercise both successful paths and expected `SolverError` raises. All logic within `Solver` (e.g., luby sequence generation, clause addition, back-propagation) is covered by unit tests. There are no benchmarks or performance-dependent tests.

## Conformance suite

`ci/conformance-setup.sh` prepares the external tools for `tests/conformance/test_satlib_ci.py`.

- Source of the benchmarks: SATLIB, `https://www.cs.ubc.ca/~hoos/SATLIB/Benchmarks/SAT/RND3SAT/` (`uf20-91.tar.gz`, `uf50-218.tar.gz`, `uuf50-218.tar.gz`).
- Source of the proof checker: `github.com/marijnheule/drat-trim`, downloaded as a GitHub archive at a pinned commit and built from source with `make`.
- Pins: the commit and the sha256 of each of the four archives are constants at the top of `ci/conformance-setup.sh`. They were recorded on 2026-12-26 from the sources above; neither source publishes checksums, so the pins detect later changes, not an error that was already there. The script refuses empty and placeholder values.
- In CI (`CI` or `FABRICA_CI` set) any download, checksum or build failure makes the script exit non-zero, no synthetic instance and no stand-in checker is generated, and the tests fail instead of skipping if the binary or instances are missing or if the offline marker is present. Every uf instance must be SAT with a verified model, and every uuf proof must be reported as `s VERIFIED` by the real drat-trim.
- Outside CI without network the script falls back to a small synthetic set and prints a line starting with `CONFORMANCE OFFLINE FALLBACK:` stating the results are not SATLIB conformance. The tests skip locally in that case.
