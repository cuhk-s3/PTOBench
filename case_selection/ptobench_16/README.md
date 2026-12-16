# PTOBench-16

`PTOBench-16` is a deterministic, score-blind 16-task stratified subset of `PTOBench-40` designed for controlled agent intervention experiments.

- **Device Scale**: 8 single-NPU, 4 2-NPU, 2 4-NPU, and 2 8-NPU tasks (exact 50% / 25% / 12.5% / 12.5% proportions matching `PTOBench-40`).
- **Granularity**: 3 operator-level, 11 subgraph-level, and 2 model-level tasks covering all 9 operator categories, one intact 2->4->8 MoE EP triplet, and all 4 optimization-space case-study tasks.
- **Manifests**: `cases.csv` (tabular summary) and `ptobench_16.json` (structured metadata and selection rules).
