"""CI conformance: real SATLIB instances and the real drat-trim binary."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from cdcl_sat_solver import Solver, parse_dimacs, verify_model, verify_rup_proof

SUITES: dict[str, str] = {"uf20": "SAT", "uf50": "SAT", "uuf50": "UNSAT"}


def _in_ci() -> bool:
    return bool(os.environ.get("CI") or os.environ.get("FABRICA_CI"))


def _cache_dir() -> Path:
    root = Path(__file__).resolve().parents[2]
    return Path(os.environ.get("CONFORMANCE_CACHE_DIR", str(root / ".cache" / "conformance")))


def _missing(reason: str) -> None:
    if _in_ci():
        pytest.fail(reason)
    pytest.skip(reason)


def _drat_trim() -> Path | None:
    candidate = _cache_dir() / "bin" / "drat-trim"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return candidate
    found = shutil.which("drat-trim")
    return Path(found) if found else None


@pytest.mark.conformance
def test_satlib_instances_with_real_drat_trim(tmp_path: Path) -> None:
    """Every uf instance is SAT with a valid model; every uuf proof is VERIFIED by drat-trim."""
    satlib = _cache_dir() / "satlib"
    if (satlib / "OFFLINE_FALLBACK").exists():
        _missing("synthetic offline fallback present; not SATLIB conformance")
    drat = _drat_trim()
    if drat is None:
        _missing("real drat-trim binary missing; run ci/conformance-setup.sh")
        return
    for suite, expected in SUITES.items():
        files = sorted((satlib / suite).rglob("*.cnf"))
        if not files:
            _missing(f"SATLIB suite {suite} missing; run ci/conformance-setup.sh")
            return
        for cnf in files:
            num_vars, clauses = parse_dimacs(cnf.read_text(encoding="utf-8"))
            solver = Solver(num_vars=num_vars)
            for clause in clauses:
                solver.add_clause(clause)
            proof = tmp_path / f"{suite}-{cnf.stem}.drat"
            result = solver.solve(proof_path=str(proof) if expected == "UNSAT" else None)
            assert result.status == expected, cnf.name
            if expected == "SAT":
                assert result.model is not None
                assert verify_model(clauses, result.model) is True
            else:
                assert verify_rup_proof(clauses, str(proof)) is True
                proc = subprocess.run(
                    [str(drat), str(cnf), str(proof)],
                    capture_output=True,
                    text=True,
                    check=False,
                    timeout=600,
                )
                assert "s VERIFIED" in proc.stdout, cnf.name
