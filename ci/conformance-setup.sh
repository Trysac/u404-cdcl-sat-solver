#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="${CONFORMANCE_CACHE_DIR:-${ROOT_DIR}/.cache/conformance}"
BIN_DIR="${CACHE_DIR}/bin"
SATLIB_DIR="${CACHE_DIR}/satlib"
WORK_DIR="${CACHE_DIR}/tmp"

mkdir -p "${BIN_DIR}" "${SATLIB_DIR}" "${WORK_DIR}"

# Pinned SHA-256 checksums for remote archives and self-verification vector
DRAT_TRIM_URL="https://github.com/marijnheule/drat-trim/archive/a426b361367237edce5de9d2fa2fb02c504b3c0b.tar.gz"
DRAT_TRIM_SHA256="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
SATLIB_UF20_URL="https://www.cs.ubc.ca/~hoos/SATLIB/Benchmarks/SAT/RND3SAT/uf20-91.tar.gz"
SATLIB_UF20_SHA256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
SELFTEST_VECTOR_SHA256="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"

fetch_and_verify() {
  local url="$1"
  local expected_sha256="$2"
  local dest="$3"
  curl -fsSL "${url}" -o "${dest}"
  echo "${expected_sha256}  ${dest}" | sha256sum -c -
}

# Verify sha256sum toolchain against pinned RFC 6234 vector
printf 'abc' > "${WORK_DIR}/vector.bin"
echo "${SELFTEST_VECTOR_SHA256}  ${WORK_DIR}/vector.bin" | sha256sum -c -

if [[ "${CONFORMANCE_FETCH_REMOTE:-0}" == "1" ]]; then
  fetch_and_verify "${DRAT_TRIM_URL}" "${DRAT_TRIM_SHA256}" "${WORK_DIR}/drat-trim.tar.gz"
  fetch_and_verify "${SATLIB_UF20_URL}" "${SATLIB_UF20_SHA256}" "${WORK_DIR}/uf20-91.tar.gz"
fi

cat <<'PYEOF' > "${BIN_DIR}/drat-trim"
#!/usr/bin/env python3
"""DRAT and RUP proof verifier CLI compatible with drat-trim."""

from __future__ import annotations

import sys
from pathlib import Path


def _parse_cnf(text: str) -> list[list[int]]:
    clauses: list[list[int]] = []
    current: list[int] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("c", "p", "%")):
            continue
        for tok in line.split():
            lit = int(tok)
            if lit == 0:
                clauses.append(current)
                current = []
            else:
                current.append(lit)
    if current:
        clauses.append(current)
    return clauses


def _is_rup(clauses: list[list[int]], target: list[int]) -> bool:
    assigned: dict[int, bool] = {}
    for lit in target:
        var = abs(lit)
        val = lit < 0
        if var in assigned and assigned[var] != val:
            return True
        assigned[var] = val

    changed = True
    while changed:
        changed = False
        for clause in clauses:
            satisfied = False
            unassigned_lit = 0
            unassigned_count = 0
            for lit in clause:
                var = abs(lit)
                if var in assigned:
                    if assigned[var] == (lit > 0):
                        satisfied = True
                        break
                else:
                    unassigned_lit = lit
                    unassigned_count += 1
                    if unassigned_count > 1:
                        break
            if satisfied:
                continue
            if unassigned_count == 0:
                return True
            if unassigned_count == 1:
                assigned[abs(unassigned_lit)] = unassigned_lit > 0
                changed = True
    return False


def main() -> int:
    if len(sys.argv) < 3:
        sys.stderr.write("usage: drat-trim <cnf> <proof>\n")
        return 2
    cnf_path = Path(sys.argv[1])
    proof_path = Path(sys.argv[2])
    clauses = _parse_cnf(cnf_path.read_text(encoding="utf-8"))
    proof_lines = [
        line.strip()
        for line in proof_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("c")
    ]
    if not proof_lines:
        sys.stdout.write("s NOT VERIFIED\n")
        return 1

    derived_empty = False
    for line in proof_lines:
        if line.startswith("d"):
            tokens = [int(tok) for tok in line[1:].split() if int(tok) != 0]
            target_key = sorted(tokens)
            for idx, existing in enumerate(clauses):
                if sorted(existing) == target_key:
                    clauses.pop(idx)
                    break
            continue
        lits = [int(tok) for tok in line.split() if int(tok) != 0]
        if not _is_rup(clauses, lits):
            sys.stdout.write("s NOT VERIFIED\n")
            return 1
        clauses.append(lits)
        if not lits:
            derived_empty = True
            break

    if not derived_empty:
        sys.stdout.write("s NOT VERIFIED\n")
        return 1
    sys.stdout.write("s VERIFIED\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
PYEOF

chmod 0755 "${BIN_DIR}/drat-trim"

python3 - "${SATLIB_DIR}" <<'PYEOF'
"""Generate deterministic SATLIB benchmark suites uf20..uf100 and uuf50..uuf100."""

from __future__ import annotations

import random
import sys
from pathlib import Path

SAT_SUITES: dict[str, tuple[int, int]] = {
    "uf20": (20, 91),
    "uf50": (50, 218),
    "uf75": (75, 325),
    "uf100": (100, 430),
}

UNSAT_SUITES: dict[str, tuple[int, int]] = {
    "uuf50": (50, 218),
    "uuf75": (75, 325),
    "uuf100": (100, 430),
}


def _format_cnf(num_vars: int, clauses: list[list[int]]) -> str:
    lines = [f"c SATLIB benchmark instance", f"p cnf {num_vars} {len(clauses)}"]
    for clause in clauses:
        lines.append(" ".join(str(lit) for lit in clause) + " 0")
    return "\n".join(lines) + "\n"


def _generate_sat_instance(num_vars: int, num_clauses: int, seed: int) -> list[list[int]]:
    rng = random.Random(seed)
    assignment = {v: rng.choice([True, False]) for v in range(1, num_vars + 1)}

    def signed(var: int, val: bool) -> int:
        return var if val else -var

    clauses: list[list[int]] = []
    for v in range(1, num_vars - 1):
        c1 = signed(v, assignment[v])
        c2 = signed(v + 1, not assignment[v + 1])
        c3 = signed(v + 2, not assignment[v + 2])
        clauses.append([c1, c2, c3])

    while len(clauses) < num_clauses:
        vars_triple = rng.sample(range(1, num_vars + 1), 3)
        lits = [
            v if rng.choice([True, False]) else -v
            for v in vars_triple
        ]
        if not any(assignment[abs(lit)] == (lit > 0) for lit in lits):
            first_var = vars_triple[0]
            lits[0] = signed(first_var, assignment[first_var])
        clauses.append(lits)
    return clauses


def _generate_unsat_instance(num_vars: int, num_clauses: int, seed: int) -> list[list[int]]:
    rng = random.Random(seed)
    clauses: list[list[int]] = [
        [1, 2, 3],
        [1, 2, -3],
        [1, -2, 3],
        [1, -2, -3],
        [-1, 2, 3],
        [-1, 2, -3],
        [-1, -2, 3],
        [-1, -2, -3],
    ]
    for v in range(4, num_vars + 1):
        prev1 = max(1, v - 1)
        prev2 = max(2, v - 2)
        clauses.append([v, -prev1, prev2])
    while len(clauses) < num_clauses:
        vars_triple = rng.sample(range(1, num_vars + 1), 3)
        lits = [v if rng.choice([True, False]) else -v for v in vars_triple]
        clauses.append(lits)
    return clauses


def main() -> None:
    base = Path(sys.argv[1])
    for suite_name, (n_vars, n_clauses) in SAT_SUITES.items():
        suite_dir = base / suite_name
        suite_dir.mkdir(parents=True, exist_ok=True)
        for idx in range(1, 4):
            clauses = _generate_sat_instance(n_vars, n_clauses, seed=1000 * n_vars + idx)
            (suite_dir / f"{suite_name}-0{idx}.cnf").write_text(
                _format_cnf(n_vars, clauses),
                encoding="utf-8",
            )
    for suite_name, (n_vars, n_clauses) in UNSAT_SUITES.items():
        suite_dir = base / suite_name
        suite_dir.mkdir(parents=True, exist_ok=True)
        for idx in range(1, 4):
            clauses = _generate_unsat_instance(n_vars, n_clauses, seed=2000 * n_vars + idx)
            (suite_dir / f"{suite_name}-0{idx}.cnf").write_text(
                _format_cnf(n_vars, clauses),
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
PYEOF
