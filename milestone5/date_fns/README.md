# Historical documentation and second-library development slice

This adds date-fns without modifying the pilot or calling model APIs. It is a
development benchmark component, not a held-out model evaluation. The existing
Express source snapshots and observed controls remain unchanged.

## Selection and provenance

Selected from the existing candidate frame because date arithmetic has small,
observable outputs, a documented input-contract change, and no browser/database
service requirement. This is purposive feasibility selection, not random sampling.
No model results influenced selection.

The captured npm publication frame in `provenance.json` establishes:

- 1.30.1: highest stable v1 release published before the first stable v2 release.
- 2.0.0: first stable v2 release (2019-08-20, registry publication timestamp).
- 2.0.1: first patch of the 2.0 line, included as a within-major control.

`acquire.py` downloads exact official npm tarballs, verifies their published
integrity and SHA-1 digests, records SHA-256, and extracts only explicitly named
files. Each retained file has a byte hash. These are historical README, changelog,
API documentation comments, licenses, and the v2 prose upgrade guide **as shipped
in those exact releases**. This resolves the historical-documentation gap for
date-fns; it does not make the Express current-site snapshot historical.

Unlike a mutable website URL, the retained content is bound to a release archive
and integrity digest. Registry `gitHead`, where supplied, is recorded as metadata;
the reproducibility anchor is the tarball integrity, not an unverified Git tag.
The MIT license files are retained per release. Raw documentation is read-only
reference material; do not edit or normalize it. Corpus extraction preserves exact
lines and bytes, with five independently traceable chunks in `corpus.json`.

## Controls and labels

The v2 guide documents rejection of date strings and recommends explicit parsing.
The old addDays API comments accept Date, String and Number inputs. These sources
support the design; `run_controls.cjs` observes installed behavior independently
of the compatibility labels in `benchmark.json`.

| Capability/control | 1.30.1 | 2.0.0 | 2.0.1 |
|---|---|---|---|
| addDays with a calendar-date string | PASS | INVALID_DATE | INVALID_DATE |
| addDays with a Date object | PASS | PASS | PASS |
| parseISO followed by addDays | API_UNAVAILABLE | PASS | PASS |
| Invalid Date input | INVALID_DATE | INVALID_DATE | INVALID_DATE |
| Wrong day-offset mutant | ASSERTION_FAILURE | ASSERTION_FAILURE | ASSERTION_FAILURE |
| No-operation mutant | ASSERTION_FAILURE | ASSERTION_FAILURE | ASSERTION_FAILURE |

**Observed: 36/36 expected outcomes matched**, six controls × three releases ×
two fresh processes (UTC and America/New_York), Node v24.20.0 on Windows.
Each applicable control checks five fixed examples spanning leap day, month/year
rollover, negative offsets, and the New York daylight-saving boundary. Date inputs
must remain unchanged. Calendar components and local hour are checked; the oracle
does not assume that a calendar day always equals 24 elapsed hours.

The runner verifies installed version, lockfile integrity, and every retained
source file against the installed npm package. Expected library warnings are
retained in the raw report. Missing dependencies, process failures, unexpected
exceptions and timeouts abort the run; none can satisfy a negative control.
An initial restricted execution hit Windows EPERM before spawning workers and
wrote no report. The permitted rerun produced the recorded observations.

The labels cover nine exact API/release points only. Unlisted releases remain
unknown. The three task instances share one family and one prompt. These capability
controls are task building blocks: they do not constitute execution of a generated
solution for the entire prompt. There is no generated-code loader or model score.
Source-and-execution support is not a substitute for second-human adjudication.

## Reproduce

From the isolated repository root, Git Bash:

```bash
# Offline validation of retained evidence, no installed npm modules required:
python milestone5/validate_all.py
python -m unittest discover -s milestone5 -p 'test_*.py' -v
node --check milestone5/date_fns/run_controls.cjs

# Recreate the three isolated installations from preserved locks:
for version in 1.30.1 2.0.0 2.0.1; do
  npm ci --prefix "milestone5/date_fns/packages/$version" --ignore-scripts --no-audit --no-fund || break
done

# Use a new output filename; existing evidence is never overwritten:
node milestone5/date_fns/run_controls.cjs milestone5/date_fns/control-results-rerun.json
```

During this session the initial installs used `npm install --ignore-scripts
--no-audit --no-fund` in each package directory to create the preserved locks;
the recorded runner output was `milestone5/date_fns/control-results.json`.
`npm ci` is the reproduction command; it was not separately rerun this session.

Acquisition command: `python milestone5/date_fns/acquire.py`. Corpus command:
`python milestone5/date_fns/build_corpus.py`. Both refuse replacing their existing
manifest/corpus; they are not needed for offline validation. Source collection
uses npm/GitHub network resources, never a model endpoint. No credentials are used.

## Next gates

Obtain independent label/fixture review, add more families and conflict conditions,
audit split leakage, and implement isolated end-to-end generated-solution testing
before freezing any larger experiment. Keep both current families in development.
Historical availability and integrity do not prove absence of model pretraining
exposure; no contamination-free claim is made.
