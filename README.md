<p align="center">
  <img src="assets/banner.png" alt="PTOBench: More Knobs, Faster Kernels?" width="100%">
</p>

<h1 align="center">PTOBench</h1>

<p align="center">
  <strong>More Knobs, Faster Kernels? Agentic NPU Kernel Optimization from Multi-Level DSL to Runtime</strong>
</p>

<p align="center">
  <a href="cases/"><img src="https://img.shields.io/badge/Tasks-311%20Hardware--Verified-2563EB?style=flat-square" alt="311 Tasks"></a>
  <a href="case_selection/"><img src="https://img.shields.io/badge/Subsets-PTOBench--40%20%7C%2016-0D9488?style=flat-square" alt="Subsets"></a>
  <a href="environments/"><img src="https://img.shields.io/badge/Hardware-Ascend%20910B%20(1--8%20NPUs)-D97706?style=flat-square" alt="Hardware"></a>
  <a href="modes/"><img src="https://img.shields.io/badge/Agent%20Modes-6%20Official-4F46E5?style=flat-square" alt="Agent Modes"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-059669?style=flat-square" alt="License"></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> •
  <a href="#evaluation-protocol">Evaluation Protocol</a> •
  <a href="#benchmark-suite">Benchmark Suite</a> •
  <a href="#four-layer-optimization-space">Optimization Space</a> •
  <a href="#official-agent-modes">Agent Modes</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#license">License</a>
</p>

---

## Overview

**PTOBench** is an open, sandboxed benchmark and empirical testbed for evaluating autonomous coding agents on production-scale Ascend NPU kernel optimization across the multi-level **PyPTO / PTOAS / PTO-ISA / Simpler** software stack.

> [!NOTE]
> Unlike single-file kernel-synthesis benchmarks that start from unoptimized reference scripts on a single accelerator, PTOBench starts from working production-style PyPTO programs spanning **1 to 8 NPUs**, opens a **four-layer (L1–L4)** editable stack from DSL to compiler/runtime source, provides a **0-budget offline CPU toolchain**, and enforces **OS-level Bubblewrap isolation** plus an **out-of-process external referee** to prevent reward hacking.

---

## Evaluation Protocol

- **OS-Enforced Bubblewrap Sandbox (`evaluator/isolation.py`)**: Runs agents as an unprivileged user (`ptobench-agent`) with zero `/dev/davinci*` device-node access and masked internal IPC.
- **0-Budget Offline CPU Toolchain (`ptobench-toolchain`)**: Lets agents run `compile`, `lock-ir`, `checkout`, `diff`, and `build` locally on CPU so syntax and build checks never consume scarce NPU actions.
- **Out-of-Process External Referee (`evaluator/`)**: Enforces runtime API interception, pre-round output overwriting, secret-round and final-round numerical auditing, cross-round launch/handle consistency checks, and a majority-gated adaptive wall-clock floor.
- **Two-Stage Evaluation**: Fast exploration timing (`2` warmup + `3` measured rounds) under a shared `B = 60` hardware-action budget, followed by an independent clean final verification pass (`5` warmup + `10` measured rounds).

---

## Benchmark Suite

PTOBench includes **311** hardware-verified tasks ([`cases/`](cases/), [`sealed_assets/`](sealed_assets/)) together with two deterministic, stratified evaluation subsets ([`case_selection/`](case_selection/)):

| Suite | Total | Operator / Subgraph / Model | 1 / 2 / 4 / 8 NPUs | Purpose |
| :--- | :---: | :---: | :---: | :--- |
| **Full Suite** | **311** | `50` / `251` / `10` | `210` / `54` / `24` / `23` | Complete hardware-verified benchmark corpus (TP, EP, CP) |
| **[`PTOBench-40`](case_selection/ptobench_40/cases.csv)** | **40** | `8` / `27` / `5` | `20` / `10` / `5` / `5` | De-confounded primary evaluation suite (incl. three `2→4→8` NPU triplets) |
| **[`PTOBench-16`](case_selection/ptobench_16/cases.csv)** | **16** | `3` / `11` / `2` | `8` / `4` / `2` / `2` | Score-blind stratified subset (median baseline CV `1.08%`) for controlled interventions |

---

## Four-Layer Optimization Space

| Layer | Editable Surface | Concrete Levers |
| :---: | :--- | :--- |
| **L1** | **PyPTO Program Code** (`candidate/*.py`) | Tiling, kernel fusion, data layout, software pipelining, compute–communication overlap |
| **L2** | **Compiler & Runtime Options** (`candidate/tuning.json`) | PyPTO planners/passes, `ptoas` sync/reuse flags, safe `ccec`/host flags, `simpler` ring & AICPU config |
| **L3** | **Generated IR & Device Kernels** (`candidate/ir_override/`) | Direct inspection and override of emitted `.pto` MLIR, AICore/AIV `.cpp` kernels, and host orchestration |
| **L4** | **Compiler & Runtime Source** (`candidate/toolchain/<comp>/`) | Lightweight source patches against read-only upstream trees (`pypto_python`, `pypto_cpp`, `pto_isa`, `simpler`) |

---

## Official Agent Modes

All six modes under [`modes/`](modes/) share the unified sandboxed evaluation protocol (`B = 60` shared hardware actions across `evaluate` and `profile`, plus 0-budget `fork` and `ptobench-toolchain`):

| Mode | Directory | Description |
| :--- | :--- | :--- |
| **Basic** | [`modes/basic`](modes/basic/) | Minimal unified `Pi` baseline (3-line instruction + `evaluate`/`profile`/`fork` + `ptobench-toolchain`) |
| **Basic + Wiki** | [`modes/basic_wiki`](modes/basic_wiki/) | `Basic` + read-only curated PyPTO / PTOAS / PTO-ISA / Simpler reference wiki ([`pto_wiki/pypto_wiki/`](pto_wiki/pypto_wiki/)) |
| **Basic + Diagnostics** | [`modes/basic_tool`](modes/basic_tool/) | `Basic` + nine read-only structured profiling and IR diagnostic tools (`PTOAnalyzer`) |
| **Basic + Wiki + Diagnostics** | [`modes/basic_wiki-tool`](modes/basic_wiki-tool/) | Full `2×2` combination of `Wiki` and `Diagnostics` |
| **CANNBot** | [`modes/cannbot`](modes/cannbot/) | Frozen upstream multi-stage agent workflow with SHA-256 verified skills |
| **Two-Stage Relay** | [`modes/two-stage`](modes/two-stage/) | Minimal fresh-context two-stage relay sharing the same `B = 60` hardware-action budget |

---

## Repository Layout

<details>
<summary>Click to expand full directory structure</summary>

```text
PTOBench/
├── ptobench                 # CLI for direct task inspection and local evaluation
├── pto-launcher             # Session launcher for running agentic optimization experiments
├── launcher/                # Experiment orchestration and preflight validation
├── evaluator/               # Sandbox, external referee, 0-budget toolchain, and unit tests
├── modes/                   # 6 official agent modes + shared provider/harness adapters
├── cases/                   # 311 public task workspaces and starting implementations
├── sealed_assets/           # Per-task evaluation harnesses, comparators, and fixture policies
├── environments/            # Hardware/software environment specifications (66 profiles + LOCK.json)
├── case_selection/          # PTOBench-40 and PTOBench-16 stratified evaluation manifests
├── pto_wiki/pypto_wiki/     # Curated reference documentation for PyPTO, PTOAS, PTO-ISA, Simpler
├── examples/                # Canonical launcher YAML configurations (basic, cannbot, two-stage)
├── assets/                  # Repository hero banner
└── requirements.txt         # Python dependencies
```

</details>

---

## Quick Start

### 1. Prerequisites
- **Hardware & Stack**: Huawei Ascend NPU host (1–8 cards) with CANN toolkit (`ccec`, runtime libraries), `ptoas`, `PyPTO`, `pto-isa`, and `simpler`.
- **Isolation & Agent CLI**: Linux `bwrap` (Bubblewrap) for official sandboxed runs; Node.js + `@earendil-works/pi-coding-agent` (`pi` CLI).

```bash
pip install -r requirements.txt
```

### 2. Configure Environment & Provider
```bash
export PTOBENCH_PTOAS_ROOT=/path/to/ptoas
export PTOBENCH_SEALED_ROOT=/path/to/sealed_fixtures   # Pre-staged binary fixture store
export PTOBENCH_SANDBOX=1

# Per-process LLM overrides (or copy modes/<mode>/.env.example -> .env)
export PTOBENCH_LLM_BASE_URL="https://api.example.com/v1"
export PTOBENCH_LLM_MODEL="your-model-id"
export PTOBENCH_LLM_REASONING="high"
export PYPTO_PROVIDER_API_KEY="your-api-key"
```

### 3. Run an Optimization Session
```bash
# Single session (Basic mode, B = 60 hardware actions)
./pto-launcher run examples/basic.yaml

# Optional: socket-isolated concurrent single-NPU execution
PTOBENCH_DEVICE_IDS=1 CMAKE_BUILD_PARALLEL_LEVEL=16 MAKEFLAGS=-j16 \
  taskset -c 0-47 ./pto-launcher run examples/basic.yaml
```
> For formal benchmarking after concurrent exploration, re-verify the selected final snapshots serially on an idle node via `evaluator/evaluate.py --phase all --profile-mode clean --measurement-mode formal`.

### 4. Run CPU Unit Tests
```bash
python3 -m unittest discover -s evaluator/tests -p 'test_*.py'
python3 -m unittest discover -s modes/two-stage/tests -p 'test_*.py'
```

---

## License

This project is released under the **Apache License 2.0**. See [LICENSE](LICENSE) for details.
