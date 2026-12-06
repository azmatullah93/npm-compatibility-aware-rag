# DocPrompting retrieval-component reproduction, December 6

Scope: executed official two-stage BM25 retrieval on original tldr development and test inputs. No generator inference or training; not a full reproduction of DocPrompting.

Upstream: https://github.com/shuyanzhou/docprompting at b7e0e626d47a0649090465bb15c91192fee8777f.
Paper: https://arxiv.org/abs/2207.05987 (v3, Table 4).
Data: official README Google Drive download; archive SHA256 9d2b7fa5ac68b4ff1e2b3b95b4007c18cc3db06e43c41dfd072e254047d1dd1a.

Environment: Windows host Intel i7-7600U, 7.9 GiB RAM; Docker approximately 3.77 GiB. Elasticsearch 7.17.9 (1 GiB Java heap, 2 GiB container limit); Python 3.11.11 Debian bookworm container (1 GiB limit). These are reconstruction choices, not verified original paper versions. Image digests and frozen Python dependencies are included.

Indexed 1,927 command manuals and 439,064 paragraphs. Development: 1,845 queries, 9,225 second-stage records. Test: 928 queries, 4,640 second-stage records. No empty rankings in either stage/split. Second-stage completion is not a validated paragraph-recall score.

| Development k | Published Table 4 (%) | Upstream substring (%) | Exact command (%) |
|---|---:|---:|---:|
|1|32.81|32.7913|31.5989|
|5|51.73|51.7073|50.8401|
|10|59.86|59.7832|58.8618|
|20|62.01|66.1247|65.2033|

Table 4 reports retrieval performance on development data. Our comparison uses the official stage-one command-hit evaluator; its substring condition can credit a different command containing the gold name. Exact matching is a separately labeled sensitivity analysis. Agreement is close at k=1,5,10; the +4.11 percentage-point difference at k=20 remains unexplained. Environment differences are possible factors, not demonstrated causes. Do not claim exact numerical replication, generalization of the npm method to tldr, or reproduction of generation results.

## Evidence and reproduction

The audit hashes original input/code/output files relative to the external reproduction directory. Logs retain upstream evaluation output. Compact gzip files retain question IDs, command IDs, rankings and scores, omitting query text and documentation. They are derived artifacts; their hashes differ from full upstream JSON. Original files remain in the researcher reproduction directory. SHA256SUMS.json binds the packaged artifacts.

To reproduce, obtain the pinned upstream revision and official dataset from its README, extract tldr under data/tldr, install the versions in environment-cpu.txt, and start isolated Elasticsearch 7.17.9 on localhost:9200. From the upstream root, with PYTHONPATH set to that root, run:

```bash
python retriever/bm25/main.py --retrieval_stage 0
python retriever/bm25/main.py --retrieval_stage 1 --split cmd_dev
python retriever/bm25/main.py --retrieval_stage 2 --split cmd_dev
python retriever/bm25/main.py --retrieval_stage 1 --split cmd_test
python retriever/bm25/main.py --retrieval_stage 2 --split cmd_test
```

Use a fresh work directory: upstream skips existing ranking outputs. Stage zero rebuilds its named indexes; use a dedicated Elasticsearch instance. Never point this workflow at pilot workspaces or a shared index.
