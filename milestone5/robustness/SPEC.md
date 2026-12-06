# Frozen specification: metadata-decision stress v1

Prepared 2026-12-06 before executing this stress experiment. Existing clean results
were known and informed the question, so this is an exploratory extension, not a
retrospectively preregistered confirmatory study. Preserve this file unchanged with
each run's hash manifest. No API calls, downloads or writes to pilot inputs.

## Question and scope

How sensitive are exact-version and API-range filtering to absent or incorrect
eligibility information, relative to unchanged unfiltered ranking?

Use the supplied 39 authored snippets and 42 curated tasks (21 API families),
three npm packages, six methods. These are NOT Milestone 5's authentic corpus or a
new held-out set. No claims about model-generated code, independent compatibility
ground truth, or population-level generalization are supported by this experiment.

## Baseline gate

Freeze reviewed JSON inputs by canonical-content hashes and code by Python AST
hashes (line endings/comments do not change semantics). Record raw SHA-256 at run
time. Recompute all 252 clean task/method rankings and require exact ordered Top-3
IDs and matching Top-1, R@3, MRR@3, abstention against the archived CSV before any
stress results. Abort on mismatch; never silently change sklearn parameters,
ignore differences, or replace the archived CSV. This verifies the project's own
baseline, NOT a reproduction of DocPrompting's published results.

BM25 k1=1.5, b=.75; LSA dimensions=16, random_state=0; existing implementations,
query text, package candidate pool, target release, gold IDs, and k=3 unchanged.
No parameter search. Both NumPy and scikit-learn must already be installed.

## Perturbations

Scenarios: missing metadata and flipped eligibility. Nominal rates 0, 10%, 25%,
50%; seeds 0 through 19. Independently shuffle sorted document IDs within each
package with a documented deterministic string seed. Select round-half-up(n*p)
IDs from each package. The same seed gives nested sets across severity levels;
the same sets apply to both scenarios, retrievers and constraints. There are 13
documents per package, so realized rates are 0/39, 3/39, 9/39, 21/39, approximately
0%, 7.69%, 23.08%, 53.85%. Always report realized rates alongside nominal levels.

Construct clean eligibility matrices from original exact tags/ranges at the tested
release points. For selected documents, missing metadata makes gated eligibility
false (fail closed); flipped metadata complements the eligibility boolean for
EVERY tested release. Original documents themselves are never edited. Flipping
can make an originally shared document ineligible for both releases, or a wrong
release eligible. It is a controlled DECISION-LEVEL stress simulation, not an
empirical distribution of naturally occurring malformed semver tags or intervals.
Equal document exposure does not imply equal numbers of useful labels removed
for exact and range filtering. No missing-metadata fallback is introduced.

Unfiltered ranking ignores all perturbations and must remain identical. Reuse
clean ranking scores because text never changes; explicitly do NOT time cached
stress evaluation as retrieval latency. Clean outcomes repeated across seeds and
scenarios are controls, not independent repetitions.

## Outcomes and analysis

For each of 40,320 task/method/scenario/rate/seed rows retain ranked IDs, Top-1,
gold Recall@3, MRR@3, abstention, gold eligibility, and the fraction of queries
whose returned top result violates the ORIGINAL author-assigned range. The latter
is an annotation-consistency diagnostic, not verified runtime incompatibility.
Abstentions contribute zero to that diagnostic and are reported separately.

Aggregate per seed on all 42 tasks and separately on 36 breaking and six stable
tasks. Report seed means and 2.5/97.5 percentiles describing perturbation variation;
these are NOT population confidence intervals. Retain paired range-minus-exact
differences for each seed/subset/model; positive is favorable for accuracy and
negative is favorable for abstention/label violation. Do not treat seeds, both
releases of an API, or duplicated baselines as extra independent tasks. No p-values
or claims of statistical significance are planned. Preserve wins, ties and losses.

## Efficiency

Measure each model's index construction once (descriptive observation only).
For clean retrieval, perform three warm-up passes then ten measured passes of
42 queries for each of six methods, randomizing condition/query order reproducibly.
Record 2,520 query times and median/p95. Timing includes query scoring, sorting and
filtering using precomputed eligibility; excludes index fitting, candidate-pool
construction, metadata parsing, I/O and model generation. It is a small in-memory
CPU microbenchmark, not service latency or a large-corpus scalability result.

## Output and interpretation gates

All outputs go to a NEW directory supplied by --output; existing destinations
are rejected. A failed run retains FAILED.json, never a successful manifest.
Record versions, platform, code/input/output hashes, exact corruption sets, raw
results and per-seed tables. Check original input bytes unchanged after the run.
Do not substitute these tests for publication-baseline reproduction, and do not
claim this completes the assignment's end-to-end generation requirements.

Commands from the repository root:

    python -m unittest discover -s milestone5/robustness -p 'test_*.py' -v
    python milestone5/robustness/run.py --output milestone5/robustness/results-dec06

Do not run the second command unless tests pass. Do not push or call the old
evaluate_stage3.py: it overwrites pilot result files. If dependencies are missing,
stop and use the existing research Python environment; do not install blindly.
