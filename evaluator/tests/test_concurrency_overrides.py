import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "evaluator"))

import common
import isolation
import pi_shell_wrapper
import sandbox_supervisor
from modes._shared import config as shared_config
from modes._shared import provider as shared_provider


class DeviceOverrideTests(unittest.TestCase):
    def _case(self, cid):
        suite, name = cid.split(".", 1)
        return common.read_json(REPO / "cases" / suite / name / "case.json")

    def test_single_npu_override_including_default_device6(self):
        c1 = self._case("deepseek_v4_flash_mtp.sample_pro")
        c10 = self._case("deepseek_v4_flash_dspark.prefill_csa_pro")
        with patch.dict(os.environ, {"PTOBENCH_DEVICE_IDS": "5"}):
            self.assertEqual(common._environment_profile(c1)["device"], 5)
            self.assertEqual(common._environment_profile(c10)["device"], 5)

    def test_two_npu_override(self):
        c8 = self._case("deepseek_v4.lm_head_tp2_pro")
        with patch.dict(os.environ, {"PTOBENCH_DEVICE_IDS": "4,6"}):
            prof = common._environment_profile(c8)
            self.assertEqual(prof["device"], 4)
            self.assertEqual(prof["runtime"]["device_ids"], [4, 6])

    def test_fail_closed_on_arity_mismatch_or_duplicates(self):
        c1 = self._case("deepseek_v4_flash_mtp.sample_pro")
        c8 = self._case("deepseek_v4.lm_head_tp2_pro")
        with patch.dict(os.environ, {"PTOBENCH_DEVICE_IDS": "1,3"}):
            with self.assertRaises(ValueError):
                common._environment_profile(c1)
        with patch.dict(os.environ, {"PTOBENCH_DEVICE_IDS": "1"}):
            with self.assertRaises(ValueError):
                common._environment_profile(c8)
        with patch.dict(os.environ, {"PTOBENCH_DEVICE_IDS": "1,1"}):
            with self.assertRaises(ValueError):
                common._environment_profile(c8)


class IsolationEnvTests(unittest.TestCase):
    def test_host_overrides_stripped_and_build_caps_preserved(self):
        env = {
            **os.environ,
            "PTOBENCH_DEVICE_IDS": "1",
            "PTOBENCH_LLM_MODEL": "MiniMax-M4",
            "PTOBENCH_LLM_BASE_URL": "https://api.example.com/v1",
            "CMAKE_BUILD_PARALLEL_LEVEL": "16",
            "MAKEFLAGS": "-j16",
            "OMP_NUM_THREADS": "8",
        }
        cleaned = isolation.clean_environment(env)
        self.assertNotIn("PTOBENCH_DEVICE_IDS", cleaned)
        self.assertNotIn("PTOBENCH_LLM_MODEL", cleaned)
        self.assertNotIn("PTOBENCH_LLM_BASE_URL", cleaned)
        self.assertEqual(cleaned["CMAKE_BUILD_PARALLEL_LEVEL"], "16")
        self.assertEqual(cleaned["MAKEFLAGS"], "-j16")
        self.assertEqual(cleaned["OMP_NUM_THREADS"], "8")

        agent_env = isolation.agent_environment(env)
        self.assertNotIn("PTOBENCH_DEVICE_IDS", agent_env)
        self.assertEqual(agent_env["CMAKE_BUILD_PARALLEL_LEVEL"], "16")
        self.assertEqual(agent_env["MAKEFLAGS"], "-j16")
        self.assertEqual(agent_env["OMP_NUM_THREADS"], "8")

        # Host-side CLI broker MUST forward PTOBENCH_DEVICE_IDS while clean/agent envs keep it stripped
        cli_env = sandbox_supervisor._build_cli_environment(env, Path("/tmp/sess"), "/usr/bin/bwrap")
        self.assertEqual(cli_env["PTOBENCH_DEVICE_IDS"], "1")
        self.assertEqual(cli_env["CMAKE_BUILD_PARALLEL_LEVEL"], "16")

        # Pi shell wrapper MUST preserve build/thread caps
        for key in ("CMAKE_BUILD_PARALLEL_LEVEL", "MAKEFLAGS", "OMP_NUM_THREADS"):
            self.assertIn(key, pi_shell_wrapper.ALLOWED_NAMES)


class ProviderOverrideAllModesTests(unittest.TestCase):
    def test_all_implemented_modes_honor_env_overrides(self):
        mode_dirs = sorted(
            p for p in (REPO / "modes").iterdir()
            if p.is_dir() and (p / ".env.example").is_file() and (p / "mode.yaml").is_file()
        )
        self.assertGreaterEqual(len(mode_dirs), 6)
        base_profile = shared_config.load_profile("pi", "default")
        for mdir in mode_dirs:
            overrides = {
                "PTOBENCH_ENV_FILE": str(mdir / ".env.example"),
                "PTOBENCH_LLM_BASE_URL": "https://api.example.com/v1",
                "PTOBENCH_LLM_MODEL": "gpt-6.3-astra",
                "PTOBENCH_LLM_REASONING": "high",
                "PYPTO_PROVIDER_API_KEY": "test-dummy-key",
            }
            with patch.dict(os.environ, overrides):
                cfg = shared_provider.configure(base_profile, mdir)
                self.assertEqual(cfg["mode_provider"]["base_url"], "https://api.example.com/v1", mdir.name)
                self.assertEqual(cfg["mode_provider"]["model"]["id"], "gpt-6.3-astra", mdir.name)
                self.assertEqual(cfg["reasoning"], "high", mdir.name)


if __name__ == "__main__":
    unittest.main()
