# Benchmark design review and local-only extension

This is an assistant/author self-review of the implementation and retained evidence,
not independent human adjudication. No new model requests, npm downloads or GitHub
Actions runs were used. The frozen pilot and existing observation files were not edited.

## Findings and disposition

| Finding | Disposition |
|---|---|
| Capability checks do not cover every requirement of the full programming prompts. In particular the calendar helper output formatter and the explicit missing-argument wrapper are not evaluated end to end. | Keep these as development capability controls. Do not report task success or model Pass@1. Complete reference-solution tests remain a prerequisite for generation. |
| Several releases, fixtures and time zones reuse the same API behavior. They are correlated. | The top-level summary now says development task families, rather than independent task families. Four families across two libraries are not four statistically independent samples. Older per-slice terminology is retained for history and must not be interpreted statistically. |
| Ground-truth expectations and fixtures share an author. | Source and runtime evidence support the expected behavior but do not replace second-human review. Independent adjudication remains pending. |
| Corpus/source integrity does not establish completeness or relevance of compatibility labels for whole documents. | Labels and expected outcomes remain scoped to the exact API call, release and tested input domain. No broad version intervals are inferred. |
| The sample is purposive, small and already inspected. | Keep every current family in development; do not move these examples into a held-out test split later. |
| New local snapshots were copied from existing installed packages, not freshly acquired tarballs. | Record that limitation explicitly in provenance; bind to preserved lock hashes and the prior package acquisition record. Do not claim independent re-verification of the tarballs. |
| CI is blocked by account billing, and the user requested local work only. | No push or Actions rerun. New checks are local; existing CI still covers its original two families only. |

## Two added families

1. **Formatting tokens:** v1 calendar-year/month/day tokens versus v2 Unicode
   tokens, including rejection of protected old tokens. Three dates cover leap
   day and the year boundary. A minutes-instead-of-month mutant and a constant
   output mutant must be rejected.
2. **Comparison arity:** isAfter with earlier/later/equal dates and a missing
   second argument. The v1 missing-argument observation is false; v2 throws
   TypeError. Swapped-argument and always-true mutants must be rejected. This
   describes the raw library contract, not validation of the prompt's wrapper.

Both use the already installed 1.30.1, 2.0.0 and 2.0.1 packages in UTC and
America/New_York. The retained v2 upgrade guide's **New formatting tokens** and
**TypeError** sections, together with release-specific format/isAfter API comments,
support the selected differences. The new snapshots and hashes are in
`extra_families/provenance.json`; expected matrices, prompts and exact fixture
inputs are in `extra_families/benchmark.json`.

Observed local run: **48/48 expected outcomes matched** (two families × four
controls × three releases × two zones). These are trusted-control outcomes, not
48 programming tasks. Raw observations are in `extra_families/control-results.json`.
The original 8 Express and 36 date-fns observations are retained unchanged, not
reclassified as newly executed observations.

## Commands (repository root)

```bash
python milestone5/validate_all.py
python -m unittest discover -s milestone5 -p 'test_*.py' -v
node --check milestone5/extra_families/run.cjs

# Optional local rerun against existing installs; use a NEW output filename:
node milestone5/extra_families/run.cjs milestone5/extra_families/local-rerun.json
```

Initial local preparation used `python milestone5/extra_families/prepare.py`, then
the runner with output `milestone5/extra_families/control-results.json`. Preparation
copies local files only and refuses overwriting snapshots/manifests. The runner
refuses overwriting reports. No package installation or network call is needed.

Next priority: make complete reference-solution tests match the task prompts,
including explicit argument validation and output formatting. Then seek an
independent reviewer before expanding into a separately frozen held-out set.
