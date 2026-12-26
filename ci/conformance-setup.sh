#!/usr/bin/env bash
# Prepares the conformance tools: real drat-trim (built from source) and real SATLIB benchmarks.
# In CI (CI or FABRICA_CI set) any download, checksum or build failure is fatal and no fallback is taken.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="${CONFORMANCE_CACHE_DIR:-${ROOT_DIR}/.cache/conformance}"
BIN_DIR="${CACHE_DIR}/bin"
SATLIB_DIR="${CACHE_DIR}/satlib"
WORK_DIR="${CACHE_DIR}/tmp"

IN_CI=0
if [[ -n "${CI:-}" || -n "${FABRICA_CI:-}" ]]; then
  IN_CI=1
fi

# ---------------------------------------------------------------------------
# Pins. Each value must be the real value for the pinned upstream artifact.
# An empty pin makes the setup fail closed (never replace with a guess).
# ---------------------------------------------------------------------------
DRAT_TRIM_COMMIT="2e3b2dc0ecf938addbd779d42877b6ed69d9a985"  # 40-hex commit of github.com/marijnheule/drat-trim
DRAT_TRIM_SHA256="a75e5a2072fa5a5493ee8504067661c6b452d45a32f889ac5b2c9470c227b58c"  # sha256 of the GitHub archive tarball for that commit
SATLIB_BASE_URL="https://www.cs.ubc.ca/~hoos/SATLIB/Benchmarks/SAT/RND3SAT"
UF20_SHA256="be2835295e8500bb28f0314eba70bd0deaff1250b187260f7b6d0772bdf111a5"  # sha256 of uf20-91.tar.gz
UF50_SHA256="a40862e52dfdce78620b037254579a02dbda8182d2879433658a4c15cb00327c"  # sha256 of uf50-218.tar.gz
UUF50_SHA256="24cc9f492673e0f975fecc56b3a4d8ac21c385cc46205d83b7491a787f43e13d"  # sha256 of uuf50-218.tar.gz

is_sha256() {
  [[ "$1" =~ ^[0-9a-f]{64}$ ]]
}

is_placeholder() {
  case "$1" in
    e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855) return 0 ;;
    ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad) return 0 ;;
  esac
  return 1
}

fetch_and_verify() {
  local url="$1" expected="$2" dest="$3"
  if ! is_sha256 "${expected}" || is_placeholder "${expected}"; then
    echo "ERROR: no valid pinned sha256 for ${url}; refusing to download" >&2
    return 1
  fi
  curl -fsSL --retry 3 "${url}" -o "${dest}" || return 1
  echo "${expected}  ${dest}" | sha256sum -c - || return 1
}

fetch_suite() {
  local name="$1" archive="$2" sha="$3"
  fetch_and_verify "${SATLIB_BASE_URL}/${archive}" "${sha}" "${WORK_DIR}/${archive}" || return 1
  mkdir -p "${SATLIB_DIR}/${name}"
  tar -xzf "${WORK_DIR}/${archive}" -C "${SATLIB_DIR}/${name}" || return 1
  if [[ -z "$(find "${SATLIB_DIR}/${name}" -name '*.cnf' -print -quit)" ]]; then
    echo "ERROR: archive ${archive} contained no .cnf file" >&2
    return 1
  fi
}

online_setup() {
  rm -rf "${WORK_DIR}" "${SATLIB_DIR}" "${BIN_DIR}"
  mkdir -p "${WORK_DIR}" "${SATLIB_DIR}" "${BIN_DIR}"
  if [[ ! "${DRAT_TRIM_COMMIT}" =~ ^[0-9a-f]{40}$ ]]; then
    echo "ERROR: DRAT_TRIM_COMMIT is not pinned to a 40-hex commit" >&2
    return 1
  fi
  fetch_and_verify "https://github.com/marijnheule/drat-trim/archive/${DRAT_TRIM_COMMIT}.tar.gz" \
    "${DRAT_TRIM_SHA256}" "${WORK_DIR}/drat-trim.tar.gz" || return 1
  mkdir -p "${WORK_DIR}/drat-trim-src"
  tar -xzf "${WORK_DIR}/drat-trim.tar.gz" -C "${WORK_DIR}/drat-trim-src" --strip-components=1 || return 1
  make -C "${WORK_DIR}/drat-trim-src" || return 1
  cp "${WORK_DIR}/drat-trim-src/drat-trim" "${BIN_DIR}/drat-trim" || return 1
  chmod 0755 "${BIN_DIR}/drat-trim"
  fetch_suite uf20 uf20-91.tar.gz "${UF20_SHA256}" || return 1
  fetch_suite uf50 uf50-218.tar.gz "${UF50_SHA256}" || return 1
  fetch_suite uuf50 uuf50-218.tar.gz "${UUF50_SHA256}" || return 1
  return 0
}

offline_fallback() {
  rm -rf "${SATLIB_DIR}" "${BIN_DIR}"
  mkdir -p "${SATLIB_DIR}" "${BIN_DIR}" "${WORK_DIR}"
  python3 - "${SATLIB_DIR}" <<'PYEOF'
import random
import sys
from pathlib import Path

base = Path(sys.argv[1])


def fmt(n, clauses):
    rows = ["c synthetic offline instance", f"p cnf {n} {len(clauses)}"]
    rows += [" ".join(map(str, c)) + " 0" for c in clauses]
    return "\n".join(rows) + "\n"


for name, n, m, sat in (("uf20", 20, 91, True), ("uf50", 50, 218, True), ("uuf50", 50, 218, False)):
    d = base / name
    d.mkdir(parents=True, exist_ok=True)
    for idx in range(1, 4):
        rng = random.Random(1000 * n + idx + (0 if sat else 7))
        plant = {v: rng.random() < 0.5 for v in range(1, n + 1)}
        clauses = []
        if not sat:
            clauses = [[a * 1, b * 2, c * 3] for a in (1, -1) for b in (1, -1) for c in (1, -1)]
        while len(clauses) < m:
            vs = rng.sample(range(1, n + 1), 3)
            cl = [v if rng.random() < 0.5 else -v for v in vs]
            if sat and not any(plant[abs(x)] == (x > 0) for x in cl):
                cl[0] = vs[0] if plant[vs[0]] else -vs[0]
            clauses.append(cl)
        (d / f"{name}-0{idx}.cnf").write_text(fmt(n, clauses), encoding="utf-8")
PYEOF
  echo "offline synthetic set" > "${SATLIB_DIR}/OFFLINE_FALLBACK"
  echo "CONFORMANCE OFFLINE FALLBACK: synthetic instances were generated and no real drat-trim was built; these results are not SATLIB conformance."
}

if [[ "${IN_CI}" == "1" ]]; then
  online_setup || { echo "ERROR: conformance setup failed in CI; no fallback is taken" >&2; exit 1; }
  echo "conformance setup complete (real SATLIB and drat-trim)"
else
  if online_setup; then
    echo "conformance setup complete (real SATLIB and drat-trim)"
  else
    offline_fallback
  fi
fi
