# Evaluation

Evaluation must compare the GraphRAG system with a documented vector-only RAG baseline on the same synthetic corpus, questions, model configuration, and compute budget. Results must include dataset version, seed, model versions, retrieval parameters, and confidence intervals or repeated-run variation where applicable.

## Required metrics

- Entity resolution: pairwise precision, recall, and F1; report false merges and missed merges separately.
- Retrieval: context recall, entity coverage for every required intermediate node in a chain, and hit rate for cited source chunks.
- Generation: claim-level faithfulness to retrieved evidence and citation accuracy (supporting citation exists and points to the correct span).
- Operations: p50/p95 end-to-end latency, retrieval latency, token usage, error rate, cache hit rate, and cost proxy.

## Acceptance thresholds

Do not invent benchmark numbers in advance. Before implementation is considered complete, the project must publish a reproducible baseline report and meet thresholds agreed from the labeled validation set. At minimum, the report must show:

1. GraphRAG pairwise F1 and false-merge rate against vector-only entity matching.
2. GraphRAG context recall and entity coverage for local and multi-hop questions against vector-only retrieval.
3. Faithfulness and citation accuracy with an adjudication protocol and sampled examples.
4. p50/p95 latency and cache behavior, including the added graph-routing overhead.

Thresholds must be configuration-driven and must fail CI for regression beyond the allowed tolerance. A metric is not a claim that hallucinations are eliminated; unsupported answers must be detected, cited as unsupported, or declined.

## Test sets

Include synthetic fixtures for aliases, rebrands, same-name firms, subsidiaries, acquisitions, leadership, jurisdictions, temporal changes, contradictory sources, and incomplete evidence. Keep train, validation, and test questions disjoint by firm where practical. Store expected entities, paths, valid-time semantics, and citation spans in versioned JSONL.
