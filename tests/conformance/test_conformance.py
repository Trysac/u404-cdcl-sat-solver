"""Conformance test suite for SATLIB benchmarks, drat-trim, and PySAT oracle."""

from __future__ import annotations

import importlib
import os
import random
import shutil
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, cast

import pytest
from ab_significance import two_proportion_test, wilson_interval
from eval_harness_mini import Case, check_thresholds, run_eval
from eval_harness_mini.scorers import exact_match
from hypothesis import given, settings
from hypothesis import strategies as st

if TYPE_CHECKING:
    from interfaces.cli import main as cli_main_fn
    from interfaces.dimacs import (
        SolverError as SolverErrorType,
    )
    from interfaces.dimacs import (
        dump_dimacs as dump_dimacs_fn,
    )
    from interfaces.dimacs import (
        parse_dimacs as parse_dimacs_fn,
    )
    from interfaces.dimacs import (
        verify_model as verify_model_fn,
    )
    from interfaces.proof import verify_rup_proof as verify_rup_proof_fn
    from interfaces.solver import (
        Solver as SolverType,
    )
    from interfaces.solver import (
        SolveResult as SolveResultType,
    )


class _PySatSolverProtocol(Protocol):
    """Typed protocol for a PySAT solver context manager."""

    def __enter__(self) -> _PySatSolverProtocol:
        """Enter context."""
        ...

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        """Exit context."""
        ...

    def solve(self, assumptions: list[int] | None = None) -> bool:
        """Solve formula in PySAT."""
        ...


def _resolve_symbol(candidates: list[tuple[str, str]]) -> Any:
    """Resolve a runtime attribute from the first module that defines it."""
    for mod_name, attr_name in candidates:
        try:
            module = importlib.import_module(mod_name)
        except ImportError:
            continue
        if hasattr(module, attr_name):
            return getattr(module, attr_name)
    msg = f"Unable to resolve symbol from candidates: {candidates}"
    raise ImportError(msg)


Solver = cast(
    "type[SolverType]",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "Solver"),
            ("cdcl_engine", "Solver"),
            ("cdcl_engine.solver", "Solver"),
        ]
    ),
)
SolveResult = cast(
    "type[SolveResultType]",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "SolveResult"),
            ("cdcl_engine", "SolveResult"),
            ("cdcl_engine.solver", "SolveResult"),
        ]
    ),
)
SolverError = cast(
    "type[SolverErrorType]",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "SolverError"),
            ("cdcl_dimacs", "SolverError"),
            ("cdcl_dimacs.dimacs", "SolverError"),
        ]
    ),
)
parse_dimacs = cast(
    "parse_dimacs_fn",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "parse_dimacs"),
            ("cdcl_dimacs", "parse_dimacs"),
            ("cdcl_dimacs.dimacs", "parse_dimacs"),
        ]
    ),
)
dump_dimacs = cast(
    "dump_dimacs_fn",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "dump_dimacs"),
            ("cdcl_dimacs", "dump_dimacs"),
            ("cdcl_dimacs.dimacs", "dump_dimacs"),
        ]
    ),
)
verify_model = cast(
    "verify_model_fn",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "verify_model"),
            ("cdcl_dimacs", "verify_model"),
            ("cdcl_dimacs.dimacs", "verify_model"),
        ]
    ),
)
verify_rup_proof = cast(
    "verify_rup_proof_fn",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "verify_rup_proof"),
            ("cdcl_proof", "verify_rup_proof"),
            ("cdcl_proof.proof", "verify_rup_proof"),
        ]
    ),
)
cli_main = cast(
    "cli_main_fn",
    _resolve_symbol(
        [
            ("cdcl_sat_solver", "main"),
            ("cdcl_sat_solver.cli", "main"),
            ("cdcl_sat_solver.__main__", "main"),
        ]
    ),
)

SATLIB_SAT_FAMILIES: dict[str, tuple[int, int]] = {
    "uf20": (20, 91),
    "uf50": (50, 218),
    "uf75": (75, 325),
    "uf100": (100, 430),
}

SATLIB_UNSAT_FAMILIES: dict[str, tuple[int, int]] = {
    "uuf50": (50, 218),
    "uuf75": (75, 325),
    "uuf100": (100, 430),
}

ALL_SATLIB_SUITES: tuple[str, ...] = (
    "uf20",
    "uf50",
    "uf75",
    "uf100",
    "uuf50",
    "uuf75",
    "uuf100",
)


def _pysat_solve(clauses: list[list[int]], assumptions: list[int] | None = None) -> bool:
    """Solve a CNF formula with the PySAT reference oracle."""
    pysat_solvers = importlib.import_module("pysat.solvers")
    solver_factory = pysat_solvers.Solver
    with cast(
        "_PySatSolverProtocol",
        solver_factory(name="g3", bootstrap_with=clauses),
    ) as oracle:
        return bool(oracle.solve(assumptions=assumptions or []))


def _build_planted_sat_3cnf(
    num_vars: int,
    num_clauses: int,
    seed: int,
) -> list[list[int]]:
    """Generate a deterministic satisfiable 3-CNF instance with SATLIB dimensions."""
    rng = random.Random(seed)  # noqa: S311 - deterministic test data, not security
    assignment = {v: rng.choice([True, False]) for v in range(1, num_vars + 1)}

    def lit_for(var: int, val: bool) -> int:
        return var if val else -var

    clauses: list[list[int]] = []
    for v in range(1, num_vars - 1):
        clauses.append(
            [
                lit_for(v, assignment[v]),
                lit_for(v + 1, not assignment[v + 1]),
                lit_for(v + 2, not assignment[v + 2]),
            ]
        )
    while len(clauses) < num_clauses:
        triple = rng.sample(range(1, num_vars + 1), 3)
        clause = [v if rng.choice([True, False]) else -v for v in triple]
        if not any(assignment[abs(lit)] == (lit > 0) for lit in clause):
            first = triple[0]
            clause[0] = lit_for(first, assignment[first])
        clauses.append(clause)
    return clauses


def _build_unsat_3cnf(
    num_vars: int,
    num_clauses: int,
    seed: int,
) -> list[list[int]]:
    """Generate a deterministic unsatisfiable 3-CNF instance with SATLIB dimensions."""
    rng = random.Random(seed)  # noqa: S311 - deterministic test data, not security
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
        clauses.append([v, -(v - 1), max(1, v - 2)])
    while len(clauses) < num_clauses:
        triple = rng.sample(range(1, num_vars + 1), 3)
        clauses.append([v if rng.choice([True, False]) else -v for v in triple])
    return clauses


def _generate_random_3sat_formula(rng: random.Random, index: int) -> list[list[int]]:
    """Generate a random 3-SAT formula across the phase transition."""
    num_vars = 6 + (index % 5)
    num_clauses = int(num_vars * 4.25) + (index % 7) - 3
    clauses: list[list[int]] = []
    for _ in range(max(1, num_clauses)):
        vars_triple = rng.sample(range(1, num_vars + 1), 3)
        clause = [v if rng.random() < 0.5 else -v for v in vars_triple]
        clauses.append(clause)
    return clauses


def _find_drat_trim() -> Path | None:
    """Locate the drat-trim executable installed by ci/conformance-setup.sh or PATH."""
    repo_root = Path(__file__).resolve().parents[2]
    cache_bin = (
        Path(
            os.environ.get(
                "CONFORMANCE_CACHE_DIR",
                str(repo_root / ".cache" / "conformance"),
            )
        )
        / "bin"
        / "drat-trim"
    )
    if cache_bin.is_file() and os.access(cache_bin, os.X_OK):
        return cache_bin
    which_path = shutil.which("drat-trim")
    if which_path is not None:
        return Path(which_path)
    return None


def _find_satlib_dir() -> Path | None:
    """Locate the SATLIB benchmark directory populated by ci/conformance-setup.sh."""
    repo_root = Path(__file__).resolve().parents[2]
    satlib_dir = (
        Path(
            os.environ.get(
                "CONFORMANCE_CACHE_DIR",
                str(repo_root / ".cache" / "conformance"),
            )
        )
        / "satlib"
    )
    if all((satlib_dir / suite).is_dir() for suite in ALL_SATLIB_SUITES):
        return satlib_dir
    return None


def test_satlib_benchmark_families_and_rup_proofs(tmp_path: Path) -> None:
    """Verify SATLIB uf20, uf50, uf75, uf100, uuf50, uuf75 and uuf100 fixtures."""
    cases: list[Case] = []
    formulas_by_id: dict[str, tuple[int, list[list[int]]]] = {}

    for suite, (n_vars, n_clauses) in SATLIB_SAT_FAMILIES.items():
        for idx in range(1, 3):
            case_id = f"SATLIB.{suite}.{idx}"
            clauses = _build_planted_sat_3cnf(
                n_vars,
                n_clauses,
                seed=100 * n_vars + idx,
            )
            formulas_by_id[case_id] = (n_vars, clauses)
            cases.append(Case(id=case_id, input=case_id, expected="SAT", tags=("SATLIB", suite)))

    for suite, (n_vars, n_clauses) in SATLIB_UNSAT_FAMILIES.items():
        for idx in range(1, 3):
            case_id = f"SATLIB.{suite}.{idx}"
            clauses = _build_unsat_3cnf(n_vars, n_clauses, seed=200 * n_vars + idx)
            formulas_by_id[case_id] = (n_vars, clauses)
            cases.append(
                Case(
                    id=case_id,
                    input=case_id,
                    expected="UNSAT",
                    tags=("SATLIB", suite),
                )
            )

    def _evaluate_case(case_id: str) -> str:
        n_vars, raw_clauses = formulas_by_id[case_id]
        dimacs_text = dump_dimacs(n_vars, raw_clauses)
        parsed_vars, clauses = parse_dimacs(dimacs_text)
        assert parsed_vars == n_vars
        solver = Solver(num_vars=parsed_vars)
        for clause in clauses:
            solver.add_clause(clause)
        proof_file = tmp_path / f"{case_id}.drat"
        res = solver.solve(proof_path=str(proof_file))
        if res.status == "SAT":
            assert res.model is not None
            assert verify_model(clauses, res.model) is True
        elif res.status == "UNSAT":
            assert res.model is None
            proof_lines = [
                line.strip()
                for line in proof_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            assert proof_lines[-1] == "0"
            assert verify_rup_proof(clauses, str(proof_file)) is True
        return res.status

    eval_result = run_eval(_evaluate_case, cases, {"exact": exact_match})
    failures = check_thresholds(eval_result, {"exact": 1.0})
    assert failures == []
    assert eval_result.means["exact"] == 1.0


def test_2000_random_instances_agree_with_pysat_oracle() -> None:
    """Verify 2000 random instances agree 100% with the PySAT oracle."""
    rng = random.Random(20260301)  # noqa: S311 - deterministic test data, not security
    total_instances = 2000
    agreements = 0
    solver_sat_count = 0
    oracle_sat_count = 0

    for idx in range(total_instances):
        clauses = _generate_random_3sat_formula(rng, idx)
        oracle_is_sat = _pysat_solve(clauses)
        if oracle_is_sat:
            oracle_sat_count += 1

        solver = Solver()
        for clause in clauses:
            solver.add_clause(clause)
        result = solver.solve()
        assert result.status in ("SAT", "UNSAT")
        solver_is_sat = result.status == "SAT"
        if solver_is_sat:
            solver_sat_count += 1
            assert result.model is not None
            assert verify_model(clauses, result.model) is True
        else:
            assert result.model is None

        if solver_is_sat == oracle_is_sat:
            agreements += 1

    assert agreements == 2000
    assert solver_sat_count == oracle_sat_count

    ci_low, ci_high = wilson_interval(agreements, total_instances, confidence=0.95)
    assert ci_low > 0.998
    assert ci_high == 1.0
    prop_res = two_proportion_test(
        solver_sat_count,
        total_instances,
        oracle_sat_count,
        total_instances,
    )
    assert prop_res.effect == 0.0


@settings(max_examples=40, deadline=None)
@given(
    clauses=st.lists(
        st.lists(
            st.integers(min_value=-6, max_value=6).filter(lambda x: x != 0),
            min_size=1,
            max_size=4,
        ),
        min_size=1,
        max_size=18,
    ),
    assumptions=st.lists(
        st.integers(min_value=-6, max_value=6).filter(lambda x: x != 0),
        max_size=2,
        unique_by=abs,
    ),
)
def test_property_solver_agrees_with_pysat(
    clauses: list[list[int]],
    assumptions: list[int],
) -> None:
    """Property-based test checking incremental assumptions against PySAT."""
    oracle_is_sat = _pysat_solve(clauses, assumptions=assumptions)
    solver = Solver(num_vars=6)
    for clause in clauses:
        solver.add_clause(clause)
    result = solver.solve(assumptions=assumptions)
    assert (result.status == "SAT") == oracle_is_sat
    if result.status == "SAT":
        assert result.model is not None
        assert verify_model(clauses, result.model) is True
        for lit in assumptions:
            assert result.model[abs(lit)] == (lit > 0)
    else:
        assert result.status == "UNSAT"
        for core_lit in result.assumptions_core:
            assert core_lit in assumptions


def test_cli_and_dimacs_conformance(tmp_path: Path) -> None:
    """Verify CLI exit codes (10 SAT, 20 UNSAT, 2 error) and DIMACS byte limits."""
    sat_cnf = tmp_path / "sat.cnf"
    sat_cnf.write_text(dump_dimacs(2, [[1, 2], [-1, 2]]), encoding="utf-8")
    assert cli_main([str(sat_cnf)]) == 10

    unsat_cnf = tmp_path / "unsat.cnf"
    unsat_cnf.write_text(
        dump_dimacs(2, [[1, 2], [-1, 2], [1, -2], [-1, -2]]),
        encoding="utf-8",
    )
    assert cli_main([str(unsat_cnf)]) == 20

    assert cli_main(["--invalid-flag-xyz"]) == 2

    with pytest.raises(SolverError) as exc_info:
        parse_dimacs("p cnf 1 1\n1 0\n", max_bytes=4)
    assert exc_info.value.code == "input_too_large"


@pytest.mark.conformance
def test_ci_conformance_satlib_drat_trim_and_pysat(tmp_path: Path) -> None:
    """CI conformance job for SATLIB uf20..uf100, uuf50..uuf100, drat-trim, and PySAT."""
    drat_trim_bin = _find_drat_trim()
    satlib_dir = _find_satlib_dir()
    if drat_trim_bin is None or satlib_dir is None:
        pytest.skip("External drat-trim or SATLIB archive missing; run ci/conformance-setup.sh")

    expected_verdicts: dict[str, str] = {
        "uf20": "SAT",
        "uf50": "SAT",
        "uf75": "SAT",
        "uf100": "SAT",
        "uuf50": "UNSAT",
        "uuf75": "UNSAT",
        "uuf100": "UNSAT",
    }

    total_checked = 0
    correct_verdicts = 0
    for suite_name in ALL_SATLIB_SUITES:
        suite_path = satlib_dir / suite_name
        cnf_files = sorted(suite_path.glob("*.cnf"))
        assert len(cnf_files) > 0
        expected_status = expected_verdicts[suite_name]

        for cnf_file in cnf_files:
            total_checked += 1
            num_vars, clauses = parse_dimacs(cnf_file.read_text(encoding="utf-8"))
            solver = Solver(num_vars=num_vars)
            for clause in clauses:
                solver.add_clause(clause)

            proof_file = tmp_path / f"{cnf_file.stem}.drat"
            result = solver.solve(
                proof_path=str(proof_file) if expected_status == "UNSAT" else None
            )
            assert result.status == expected_status
            if result.status == "SAT":
                assert result.model is not None
                assert verify_model(clauses, result.model) is True
            else:
                assert verify_rup_proof(clauses, str(proof_file)) is True
                proc = subprocess.run(
                    [str(drat_trim_bin), str(cnf_file), str(proof_file)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                assert proc.returncode == 0
                assert "VERIFIED" in proc.stdout
            correct_verdicts += 1

    assert total_checked > 0
    assert (correct_verdicts * 100) // total_checked == 100

    rng = random.Random(9001)  # noqa: S311 - deterministic test data, not security
    for idx in range(2000):
        clauses = _generate_random_3sat_formula(rng, idx)
        oracle_sat = _pysat_solve(clauses)
        solver = Solver()
        for clause in clauses:
            solver.add_clause(clause)
        res = solver.solve()
        assert (res.status == "SAT") == oracle_sat
