# Mode Adapter Protocol

Every mode under `modes/<mode_name>/` provides:
- `mode.yaml`: mode metadata and backend defaults.
- `instructions.md`: mode-specific system/workspace instructions.
- `runner.py`: entrypoint invoked by `pto-launcher` via `evaluator/sandbox_supervisor.py`.
- `.env.example`: template environment variables (can be overridden per process via `PTOBENCH_LLM_*`).
