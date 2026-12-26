# Official Agent Modes

All six official modes share the same sandboxed evaluation protocol (`B = 60` shared NPU actions across `evaluate` and `profile`, while `fork` and `ptobench-toolchain` do not consume the NPU budget):

- `basic`: Minimal plain-agent baseline (`Pi`, 3-line instruction).
- `basic_wiki`: `basic` + read-only curated `pto_wiki/pypto_wiki/` documentation.
- `basic_tool`: `basic` + structured read-only profiling and IR diagnostic tools (`Diagnostics`).
- `basic_wiki-tool`: Full 2x2 combination (`Basic + Wiki + Diagnostics`).
- `cannbot`: Frozen upstream multi-stage workflow (`CANNBot`).
- `two-stage`: Minimal two-stage fresh-context relay workflow (`Two-Stage Relay`) sharing the same `B = 60` budget.
