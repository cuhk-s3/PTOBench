# PTOBench-40

`PTOBench-40` is a deterministic, de-confounded 40-task evaluation subset of PTOBench's 311 hardware-verified NPU tasks.

- **Granularity**: 8 operator-level, 27 subgraph-level, and 5 model-level tasks.
- **Device Scale**: 20 single-NPU, 10 2-NPU, 5 4-NPU, and 5 8-NPU tasks (including an unconfounded 12/5/5/5 split inside subgraph-level tasks and three matched 2->4->8 NPU scaling triplets).
- **Manifest**: `cases.csv` lists all 40 task IDs with granularity, operator categories, NPU count, code size, editable tuning options, baseline latency, and selection role.
