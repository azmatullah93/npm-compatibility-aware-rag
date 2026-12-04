# Milestone 5: validated development slice

This directory starts a separate benchmark at pilot commit
`e5c8f70e79636aac937d05406ac93d95363a6cb8`. It does not complete or modify
the frozen Milestone 4 five-condition experiment. No model API was called.

## Local benchmark review and additional families

[Review and local reproduction commands](BENCHMARK_REVIEW_2026-11-29.md) document
the design limitations and two added families (formatting tokens and comparison
arity). Their 48 local control outcomes are retained separately under
`extra_families/`. The benchmark now contains four development families across
two libraries. This extension uses only previously installed packages; no model
APIs, new downloads or GitHub Actions runs were used. It is not yet part of the
live CI stage, which continues to target the original 44 controls.

## Automated reproducibility checks

`.github/workflows/milestone5.yml` runs on Milestone 5 branch pushes, relevant pull
requests, and manual dispatch. Linux (Ubuntu 24.04) and Windows Server 2022 jobs use
Node 22.16.0 and Python 3.12. Each validates frozen evidence, runs quality-gate unit
tests, then uses `npm ci --ignore-scripts --no-audit --no-fund` for all five exact
releases in disposable workspaces. There are no model endpoints or model secrets.

`python milestone5/ci.py --output NEW_OUTPUT_DIRECTORY` reproduces the live-check
stage locally. The directory must not already exist. It runs 8 Express and 36
date-fns controls and validates the newly produced reports with the same evidence
gates; it does not substitute the archived success reports. Historical observations,
source snapshots and lockfiles are not overwritten. The validators also retain
their default offline mode, and tests verify that a malformed live report fails
even when the archived report passes.

Each job uploads `express-live.json`, `date-fns-live.json`, environment metadata,
validation summary and installation/execution logs for 30 days, including available
logs on failure. Download artifacts for durable research archiving. A successful
workflow validates these trusted controls on that commit and environment; it is
not a model experiment, independent human adjudication, or a full benchmark claim.

## Second development slice (2026-11-29)

The initial Express slice was reviewed and committed as `f187949`.
[date_fns/README.md](date_fns/README.md) adds authentic historical documentation
shipped in three exact date-fns releases, five verbatim excerpts, nine supported
or unsupported capability points, and 36 observed controls across two time zones.
Both slices now pass **18 Python integrity tests**. Run
`python milestone5/validate_all.py` to validate both offline. Together they cover
two development families and five task instances, not five independent families.
The sections below retain the initial Express slice's scope and observations.

## Inspection and decisions

On 2026-11-29, GitHub PR #3 was open, draft, and at the same commit. Its 13
changed paths agree with the local diff against PR base `de83bc41`. There were
no discussion comments. Its description predates the archived 24-trial evidence;
do not interpret its old pending-test wording as the current research status.
The original checkout had the modified `milestone3/prompts_dry_run.jsonl` and
four untracked smoke JSON files described by the researcher. They were left in
place; this work uses a separate clone and branch `research/milestone5-vertical-slice`.

Inspected: root README, Milestone 3 tasks/documents, compatibility filtering,
generated-code runner and export contract, Milestone 4 protocol, runbook,
exploratory findings, release probes, and PR file list. The pilot corpus uses
author paraphrases and numeric ranges; its runner uses exact installed releases
and Docker for model code. Milestone 5 does not import its gold IDs or ranges.

## Contents and observed results

- `selection.json`: six-role candidate frame, explicit eligibility and release
  sampling rules, exclusions/deferments, and the convenience-selection exception
  for the first Express slice. Other libraries are candidates, not validated members.
- `provenance.json`, `sources/`: official migration-guide snapshot and two
  release-tagged application source files with API comments; commit URLs, timestamps,
  SHA-256 and temporal scope. The migration page is current-at-acquisition, NOT
  documentation proven to exist at either release date.
- `build_corpus.py`, `corpus.json`: four verbatim, line-addressed excerpts, not
  generated paraphrases. API comments and implementation excerpts are marked by
  their source kind; they are not presented as a complete prose manual corpus.
- `benchmark.json`: two paired task instances, one development family, and four
  exact-release capability labels. Labels concern API behavior, not blanket
  compatibility of an entire migration document. Unlisted releases are unknown.
- `run_controls.cjs`: trusted author fixtures only, using real installed Express
  and HTTP requests. It checks two item IDs, wrong method, unrelated path, and
  empty successful response body. Wrong-status and wrong-verb mutants must fail.
  API absence must be a specific TypeError with an absent method; other errors
  abort instead of being credited as negative controls.
- `control-results.json`: **8/8 expected outcomes matched**, Node v24.20.0 on
  Windows. This is not model Pass@1. `control-results-initial.json` preserves the
  first run before explicit response-body recording was added.
- `validate.py`, `test_quality.py`: offline provenance, corpus, matrix completeness,
  label/evidence agreement, source/install equality and mutation rejection gates.
  Final validation: **11/11 Python tests passed**; offline evidence validation and
  Node syntax check passed. Preserved lockfiles are also checked against run hashes.

The releases are Express 4.21.2 and 5.1.0. `app.del` succeeds on the old release
and is unavailable on the new one; `app.delete` succeeds on both. Both mutants
are rejected on both releases. Full raw observations, runtime, source and lock
hashes are in the report. This is independent of retrieval labels, but it is
NOT independent human adjudication. One researcher/assistant designed the
fixtures; a second reviewer remains required before benchmark freeze.

## Exact reproduction commands

From this checkout's repository root, in Git Bash:

```bash
python milestone5/validate.py
python -m unittest discover -s milestone5 -p 'test_*.py' -v
node --check milestone5/run_controls.cjs

# Reuse installed dependencies read-only. Choose a NEW output filename each run.
node milestone5/run_controls.cjs \
  C:/Users/Azmat/Downloads/RM/Research/npm-compatibility-aware-rag/milestone3/npm_workspaces \
  milestone5/control-results-rerun.json
```

The recorded run used that command with output `milestone5/control-results.json`.
An earlier test attempt failed because Windows denied temporary-directory access;
rerunning with the required access passed. It was not a benchmark failure.

For a new machine, create isolated folders `express-4_21_2` and `express-5_1_0`,
place the corresponding preserved lockfile there as `package-lock.json`, create a
package.json with `{"name":"api-evaluation","version":"1.0.0","private":true,
"dependencies":{"express":"EXACT_VERSION"}}`, and run
`npm ci --ignore-scripts --no-audit --no-fund` in each. Pass their parent directory
to the control runner. This path was not freshly installed during this session:
the observed validation reused the researcher's existing exact installations.
All writes go to the selected output; the runner does not install dependencies.

`collect_sources.py` is a network acquisition utility and refuses replacement of
existing provenance. `build_corpus.py` similarly refuses replacing its corpus.
Normal validation is offline. Do not recollect over a frozen snapshot. Upstream
tag resolution is recorded as commit hashes; tags themselves are not immutable.

## Protocol before expansion or model execution

1. Freeze a dated candidate/release frame. Audit every candidate's eligibility,
   license, migration history and executable oracle; record excluded candidates.
   The provisional six-role frame is purposive, not an npm population sample.
2. Add historical prose documentation from release commits, retain licenses and
   exact raw bytes, and separate extraction metadata from behavior labels. Review
   documentation-site licensing before redistributing this local evidence bundle.
3. Add within-major patch controls and additional migration families; include
   stable behavior, irrelevant docs, missing metadata and intentionally corrupted
   metadata. Keep corruption conditions separate from ground truth. The present
   tests exercise missing/flipped labels, not a retrieval robustness experiment.
4. Have a second reviewer adjudicate source claims and controls without seeing
   retrieval rankings or model outcomes. Disagreements remain unknown until resolved.
5. Split by migration/API family (and, where feasible, library), never by old/new
   release rows. This entire slice is development-only and cannot become held-out
   test evidence after being used to design the method. Deduplicate source chunks
   and task variants across splits; audit prompt/solution leakage.
6. Freeze tasks, oracle, prompts, corpus, retrieval budgets, missing-metadata policy,
   model/settings, repetitions and metrics before generation. Use identical task
   pairs and budgets for no retrieval, unfiltered, exact-release, applicability,
   and oracle reference conditions. Applicability on untested releases is unknown;
   do not convert four tested points into broad semantic-version intervals.
7. Require all positive controls, specific negative controls and meaningful mutants
   to pass the gate. Separate infrastructure errors from candidate failures. Use
   isolated Docker execution for future generated code, as the pilot requires;
   this host runner deliberately accepts no generated candidate source.
8. Report all outcomes including null results. Choose sample size/repetitions from
   development variance and budget; cluster uncertainty by API family. No significance,
   population-generalization, or superiority claim is supported by this slice.

No multi-library benchmark, held-out evaluation, inference of general ranges,
database persistence test, model experiment, or independent adjudication is claimed.
