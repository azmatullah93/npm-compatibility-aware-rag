# December 6 submission and reproduction guide

Branch: `research/milestone5-vertical-slice`.
Current submission: `paper/submission-ready-dec06.pdf`; editable source has the same basename with `.tex`.
Older manuscript versions remain historical snapshots. The pilot branch and files are not changed.

This version adds two workflow diagrams, a consolidated evidence table and the completed baseline-discrepancy diagnostics. The slow optional CPU feasibility run is not reported as a completed generation reproduction. User confirms no instructor feedback was given and author details are correct. Classroom submission is still required.

## Evidence map

| Study | Repository artifact | Scope |
|---|---|---|
| Retrieval/metadata stress | `milestone5/robustness/evidence-dec06/results-dec06.zip` | 42 tasks, 39 authored snippets; 40,320 repeated scored rows |
| Official DocPrompting retrieval | `milestone5/baseline_reproduction/` | Original dev/test inputs; retrieval component only; @20 discrepancy disclosed |
| Generated candidates and tests | `milestone5/generation-evidence-dec06/generation-and-sensitivity.zip` | 60 new candidates; primary and post-hoc scores kept separate |
| API-family transfer | `milestone5/transfer-evidence-dec06/transfer-run.zip` | 18 correlated query/release rows, three families, 72 repeated controls; BM25 9/15/15 and LSA 10/14/14 Top-1 counts |
| Database validation | `milestone5/database-evidence-dec06/database-validation-both-attempts.zip` | Both attempts; 23 controls and 30 Mongoose candidates in completed attempt |
| Authentic documentation controls | `milestone5/README.md` and linked slice reports | Four development families; not a held-out corpus |

The generation archive includes raw response content, prompts, protocols, copied evaluators, control fixtures, outcomes, lockfiles, installed-package metadata and sensitivity scripts. It excludes node_modules and API keys. Its manifest hashes every included file. The recorded Docker image digest was inspected at archive time, not independently recorded during execution. Original raw directories remain local and need not be committed a second time.

## Offline audit (no generation or candidate execution)

From the repository root:

```bash
python milestone5/analyze_submission.py
```

This verifies the generation archive against its manifest and recomputes condition totals, package breakdowns and paired wins/losses from stored results. No third-party Python dependencies are needed. Primary pass counts are 7,10,11,10,10; naming-sensitivity counts are 8,11,12,12,11 (none, unfiltered, exact, range, oracle). The sensitivity control gate has 18 expected passes and 24 expected rejections.

## Fresh offline retrieval study

Use the existing NumPy/scikit-learn research environment. The frozen specification and dependency metadata are retained in the robustness archive.

```bash
python -m unittest discover -s milestone5/robustness -p 'test_*.py' -v
python milestone5/robustness/run.py --output milestone5/robustness/NEW_OUTPUT_DIRECTORY
```

Use an unused destination. Do not rerun the old `evaluate_stage3.py`, which overwrites pilot outputs. Official DocPrompting commands, revision, data source and environment are documented in `milestone5/baseline_reproduction/README.md`.

## Generation reproduction boundaries

The saved `primary/protocol.json` and `primary/frozen-prompts.json` inside the generation ZIP define the requested model, all 60 prompts, condition order, source hashes, temperature and pacing. The tracked `milestone3/generate_code.py` implements the API adapter and prefix-validated resume; `milestone4/validate_generated.py` checks five complete conditions. The collector used sequential conditions and at least five seconds between request starts, with no automatic retries. Preserve that behavior for a faithful rerun. A new hosted run is optional, consumes quota and cannot be promised free: billing and availability must be checked separately. An identical model ID does not ensure identical provider weights or outputs at a later date.

Do not execute generated source on the host. For fresh executable evaluation, use a new isolated evaluator copy and the archived exact package lockfiles; install with `npm ci --ignore-scripts --no-audit --no-fund` in the corresponding package workspaces. Run the copied `run_generated_code.cjs` with `--run --accept-named-export`, original combined candidates and a new report path. Its Docker mounts expose only trial files and dependencies read-only, with networking disabled. Require the 12 trusted reference fixtures to pass first. The runner has a hard-coded workspace relative to its own location: never invoke it in a pilot checkout for new evaluation. Sensitivity scripts inside the archive show the separate modified specs and 42-control gate; local absolute paths must be adapted to a new machine. Neither installing dependencies nor rerunning candidates is necessary to recompute the reported tables.

## Paper build and submission

```bash
tectonic paper/submission-ready-dec06.tex
```

Inspect the PDF before upload. Confirm author details and any instructor feedback not recorded in this repository. Upload the PDF to Google Classroom and verify receipt before the deadline. The repository link is last in the abstract; graders should select the research branch above.

## Claims and limitations

Report the frozen evaluation as primary and naming sensitivity as post-hoc. Do not pool historical Gemini samples, trusted controls, seeds or repeated releases as independent new tasks. Range does not outperform exact filtering. Primary and naming-only Mongoose tests use spies; separate database-backed tests accept valid findOneAndUpdate operations and detect multi-record updates missed by the spies. Database results are post-hoc: none/exact/range/oracle each pass 5/6, unfiltered 4/6. The failed first control attempt and revised second attempt are retained. The offline analysis command above still covers primary and naming-only tables; database counts and file hashes are in the separate database archive manifest. The prospective new-family transfer check is limited to a convenience sample on a library used for other development controls. Broad independently sampled generalization and original DocPrompting generation-score reproduction remain unestablished. These unresolved scientific limits are not fixed by successful compilation or archive verification.
