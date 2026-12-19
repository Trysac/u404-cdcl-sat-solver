# Conformance setup fails closed on unpinned real artifacts

Status: accepted (generated, pending human review)

## Context

The conformance suite previously used synthetic instances, a Python drat-trim stand-in and placeholder hashes, so CI was green without checking anything real.

## Decision

In CI the setup downloads the real SATLIB archives and drat-trim at a pinned commit, verifies each sha256, builds drat-trim with make, and exits non-zero on any failure. Pins that are not known are left empty and rejected, never guessed. The synthetic fallback is only taken outside CI and is announced explicitly. The tests fail rather than skip in CI.

## Consequences

CI is red until maintainers fill in the real commit and sha256 pins. Once they are filled in, a green run means real SATLIB conformance. Offline local runs still work but are clearly labelled as non-conformance.
