# Fixed-retriever API-family transfer check

This is an additional, prospectively frozen evaluation after the original study.
It does not change the pilot or reinterpret existing development tasks as held out.
The date-fns library was previously used for unrelated development controls,
but is absent from the original retrieval corpus and tasks. The new families are
interval membership, inclusive daily enumeration and weekend detection.
They are a convenience sample, not a random or independently adjudicated sample.

Preparation freezes two authored queries per family at three exact releases:
1.30.1, 2.0.0 and 2.0.1. There are 18 task rows, but only three API families;
queries and releases within a family are correlated. Preparation records the
protocol and source hashes before retrieval outcomes. No tuning or replacement
of tasks after scoring is allowed. Retain failed runs as well as successful runs.

The nine documentation entries are verbatim JSDoc comments from official pinned
npm packages. Preparation downloads the three public tarballs, verifies their
previously recorded SHA-256 and npm SHA-512 integrity, and checks installed JS
bytes against them. It preserves selected complete source files and licenses.
Runtime packages are read-only; no installation or model API is required.

The original BM25 and LSA implementations/settings remain unchanged. Their
unsupervised indexes are built on the original 39 documents plus nine new
documents. Candidate selection uses the known date-fns package, identically for
all conditions. Queries and relevance labels are not used to fit the indexes.
This tests transfer of a fixed retrieval procedure, not an unchanged fitted
embedding model. LSA remains TF-IDF/SVD, not a pretrained neural model.

Positive behavior fixtures cover inclusion/exclusion and both bounds, leap-day
enumeration, singleton intervals, weekend/weekday cases and input preservation.
Wrong implementations returning false or an empty array must be rejected.
API absence is checked explicitly. The gate checks 27 document/release pairs
plus nine mutants in each of UTC and America/New_York (72 repeated expectations).
The three releases are the only supported points; range bounds do not establish
compatibility at untested releases. Fixture checks were smoke-tested before
retrieval; they are trusted author controls, not generated-code results.

Top-1 is correct if the returned document has the requested API family and its
documented invocation is supported at the target release. Multiple documents
can be relevant. Also report any-relevant Hit@3, reciprocal rank within three,
abstention, and family-level counts. These relevance rules differ from the
original single-gold-ID study: never pool their denominators or scores.
All six BM25/LSA by unconstrained/exact/range conditions are retained.

Run `run.py prepare --output NEW_DIRECTORY --packages PACKAGES_DIRECTORY`,
then `run.py run` with the same arguments. PACKAGES_DIRECTORY contains the three
version directories, each with node_modules/date-fns and package-lock.json.
Preparation alone uses free public npm downloads; scoring is offline.
The existing NumPy/scikit-learn environment is required for LSA.

No outcomes are asserted in advance. A successful result does not replace full
DocPrompting generation reproduction, independent library generalization,
external label adjudication or model-generated execution experiments.
