# Resume here

## Reference helpers validated through 3ae9da5

User-reported local terminal results:
- Comparison reference: commit 3eb42b7; 9/9 tests passed across
  date-fns 1.30.1, 2.0.0 and 2.0.1. Includes explicit missing-argument
  rejection, equal instants, input preservation and mutant rejection.
- Formatting reference: commit 3ae9da5; 9/9 tests passed in UTC and
  9/9 in America/New_York across the same releases. These are repeated
  environment checks, not 18 independent tasks.
- These are trusted reference tests, not model-generated results.
- Both helpers are committed locally. Nothing was pushed.

This supersedes the earlier instruction to implement the comparison
wrapper. Do not repeat these tests unless relevant files change.
Next bounded task: record reproducible reference-test evidence with
source hashes, installed versions, environment and machine-readable
results, without replacing historical evidence.

Working preference: provide commands for the user to execute locally.
Keep steps small and output concise. No model APIs, paid services,
GitHub Actions, pushes or pilot changes.

Updated 2026-12-04. Work only in the separate checkout, branch
`research/milestone5-vertical-slice`. Original pilot is at e5c8f70 in
`C:/Users/Azmat/Downloads/RM/Research/npm-compatibility-aware-rag`; do not alter it.

Constraints: local checks only, no model API calls, no paid services, no new
downloads unless needed and authorized. Do not push: branch pushes trigger Actions,
which is blocked by the owner's GitHub billing lock. Last pushed commit: 06705cd.

Completed: Express slice; historical date-fns 1.30.1/2.0.0/2.0.1 slice;
local-only formatting-token and comparison-arity extension; benchmark self-review.
Four development families across two libraries, not four statistically independent
samples. Independent human adjudication and full generated-solution evaluation
remain pending. Review: BENCHMARK_REVIEW_2026-11-29.md.

Observed evidence: original 8 Express controls; original 36 date-fns controls;
48 additional local controls. Retained reports are immutable. On 2026-12-04,
all 26 Python integrity tests and validate_all.py passed. Do not rerun unchanged
checks just to restate this. No paid/model calls were made.

Next bounded task: implement and validate a complete trusted reference solution
for ONE existing task family, matching all prompt requirements. Start with the
comparison wrapper's explicit missing-argument rejection. Preserve older evidence.
No new family expansion until prompt/oracle alignment is addressed.

Efficient sessions: read this file first; inspect only files relevant to the chosen
task; keep command output brief; batch independent reads; run focused tests once
after edits, rerunning only for new changes or failures. Keep a concise checkpoint
here. Do not weaken research validation to reduce usage.
