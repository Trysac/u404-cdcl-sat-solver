"""Both solvers against brute force, including repeated calls, assumptions, cores and proofs."""

from __future__ import annotations

import itertools
import random
from pathlib import Path
from typing import Any

import pytest

import cdcl_engine
import cdcl_sat_solver
from cdcl_sat_solver import verify_rup_proof

SOLVERS = [cdcl_sat_solver.Solver, cdcl_engine.Solver]


def satisfiable(num_vars: int, clauses: list[list[int]], fixed: list[int]) -> bool:
    """Try every assignment. Shares no code with the solvers."""
    for bits in itertools.product((False, True), repeat=num_vars):
        if all(bits[abs(x) - 1] == (x > 0) for x in fixed) and all(
            any(bits[abs(x) - 1] == (x > 0) for x in clause) for clause in clauses
        ):
            return True
    return False


def check_solution(
    result: Any, num_vars: int, clauses: list[list[int]], assumptions: list[int], where: str
) -> None:
    expected = satisfiable(num_vars, clauses, assumptions)
    assert result.status == ("SAT" if expected else "UNSAT"), where
    if expected:
        model = result.model
        assert set(model) >= set(range(1, num_vars + 1)), where
        assert all(model[abs(a)] == (a > 0) for a in assumptions), where
        assert all(any(model[abs(x)] == (x > 0) for x in c) for c in clauses), where
    else:
        core = result.assumptions_core
        assert set(core) <= set(assumptions), where
        assert not satisfiable(num_vars, clauses, core), f"core {core} is not enough {where}"


def run_case(solver_class: Any, seed: int, proof: Path) -> None:
    rng = random.Random(seed)  # noqa: S311
    num_vars = rng.randint(1, 7)
    solver = solver_class(num_vars=num_vars)
    clauses: list[list[int]] = []

    def literal() -> int:
        return rng.randint(1, num_vars) * rng.choice((1, -1))

    for step in range(rng.randint(1, 5)):
        for _ in range(rng.randint(0, 9)):
            # Repeated and opposite literals are allowed on purpose.
            clause = [literal() for _ in range(rng.choice((1, 2, 2, 3, 3, 3)))]
            clauses.append(clause)
            solver.add_clause(list(clause))
        assumptions = [literal() for _ in range(rng.choice((0, 0, 1, 2, 3)))]
        with_proof = rng.random() < 0.5
        result = solver.solve(list(assumptions), proof_path=str(proof) if with_proof else None)
        where = f"(seed {seed}, step {step}, clauses {clauses}, assumptions {assumptions})"
        check_solution(result, num_vars, clauses, assumptions, where)
        if with_proof and result.status == "UNSAT":
            core = result.assumptions_core
            # A proof reaches the empty clause only when the formula alone has no model.
            assert verify_rup_proof(clauses, str(proof)) == (not core), where
            if core:
                with proof.open("a", encoding="utf-8") as stream:
                    stream.write("0\n")
                assert verify_rup_proof([*clauses, *([a] for a in core)], str(proof)), where


@pytest.mark.parametrize("solver_class", SOLVERS)
@pytest.mark.parametrize("block", range(5))
def test_every_answer_equals_brute_force(solver_class: Any, block: int, tmp_path: Path) -> None:
    for seed in range(block, 2000, 5):
        run_case(solver_class, seed, tmp_path / "proof.drat")


@pytest.mark.parametrize("solver_class", SOLVERS)
def test_assumption_holds_when_every_clause_is_a_tautology(solver_class: Any) -> None:
    solver = solver_class()
    solver.add_clause([1, -1])
    result = solver.solve(assumptions=[1])
    assert result.status == "SAT"
    assert result.model == {1: True}


@pytest.mark.parametrize("solver_class", SOLVERS)
def test_opposite_assumptions_are_both_in_the_core(solver_class: Any) -> None:
    solver = solver_class(num_vars=1)
    result = solver.solve(assumptions=[1, -1])
    assert result.status == "UNSAT"
    assert sorted(result.assumptions_core) == [-1, 1]


@pytest.mark.parametrize("solver_class", SOLVERS)
def test_zero_is_not_a_literal(solver_class: Any) -> None:
    with pytest.raises(Exception, match="Invalid"):
        solver_class().add_clause([1, 0])
    with pytest.raises(Exception, match="Invalid"):
        solver_class().solve(assumptions=[0])
