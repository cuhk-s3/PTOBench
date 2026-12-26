"""Cross-mode alignment locks for the 2x2 Basic ablation matrix."""
import importlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
MODES_DIR = ROOT / 'modes'
CORE_FOUR = ('basic', 'basic_wiki', 'basic_tool', 'basic_wiki-tool')
WIKI_MODES = ('basic_wiki', 'basic_wiki-tool')
BASE_PREPARE_RECORDS = {
    'prompt.txt', 'profile.json', 'mode.json', 'backend.json', 'agent/configuration.json',
}


def _import_runner(mode_id: str):
    saved_path = list(sys.path)
    saved_local = {k: v for k, v in sys.modules.items()
                   if k == 'analyzer_adapter' or k == 'pto_analyzer' or k.startswith('pto_analyzer.')}
    try:
        return importlib.import_module(f'modes.{mode_id}.runner')
    finally:
        sys.path[:] = saved_path
        for key in [k for k in sys.modules
                    if k == 'analyzer_adapter' or k == 'pto_analyzer' or k.startswith('pto_analyzer.')]:
            if key not in saved_local:
                sys.modules.pop(key, None)
        sys.modules.update(saved_local)


def _sanitized_provider_config(profile: dict) -> dict:
    """Extract only non-sensitive provider settings; never expose keys."""
    mp = profile.get('mode_provider') or {}
    return {
        'backend': profile.get('backend'),
        'provider': mp.get('provider'),
        'base_url': mp.get('base_url'),
        'api': mp.get('api'),
        'model': mp.get('model'),
        'reasoning': mp.get('reasoning'),
        'has_api_key': bool(mp.get('api_key')),
    }


def _make_writable(root: Path):
    if not root.exists():
        return
    for parent, dirs, files in os.walk(root):
        Path(parent).chmod(0o750)
        for d in dirs:
            p = Path(parent) / d
            if not p.is_symlink():
                p.chmod(0o750)
        for f in files:
            p = Path(parent) / f
            if not p.is_symlink():
                p.chmod(0o640)


def test_four_modes_common_baseline_metadata_and_preflight():
    from launcher.methods import load_method
    from modes._shared import config as shared_config
    from modes._shared import provider as shared_provider

    assert not (MODES_DIR / 'basic/knowledge').exists()

    env_example = (MODES_DIR / 'basic/.env.example').read_bytes()
    gitignore = (MODES_DIR / 'basic/.gitignore').read_bytes()
    baseline_provider = None

    for mode_id in CORE_FOUR:
        mode_dir = MODES_DIR / mode_id
        loaded = load_method(mode_id)
        assert loaded['id'] == mode_id
        assert loaded['profile_strategy'] == 'combined'

        meta = yaml.safe_load((mode_dir / 'mode.yaml').read_text())
        assert meta['schema_version'] == 2
        assert meta['id'] == mode_id
        assert meta['implemented'] is True
        assert meta['entrypoint'] == 'runner.py'
        assert meta['profile_strategy'] == 'combined'

        assert (mode_dir / '.env.example').read_bytes() == env_example, mode_id
        assert (mode_dir / '.gitignore').read_bytes() == gitignore, mode_id

        runner = _import_runner(mode_id)
        with pytest.raises(runner.ConfigError, match='Pi') as exc_info:
            runner.preflight({'experiment': {'mode': mode_id, 'optimizer': {'backend': 'codex', 'profile': 'default'}}})
        assert getattr(exc_info.value, 'error_code', None) == 'invalid_request'

        env_override = None if (mode_dir / '.env').is_file() else str(mode_dir / '.env.example')
        prev_env = os.environ.get('PTOBENCH_ENV_FILE')
        prev_key = os.environ.get('PYPTO_PROVIDER_API_KEY')
        try:
            if env_override is not None:
                os.environ['PTOBENCH_ENV_FILE'] = env_override
                if not prev_key:
                    os.environ['PYPTO_PROVIDER_API_KEY'] = 'test-dummy-key'
            configured = shared_provider.configure(shared_config.load_profile('pi', 'default'), mode_dir)
        finally:
            if prev_env is None:
                os.environ.pop('PTOBENCH_ENV_FILE', None)
            else:
                os.environ['PTOBENCH_ENV_FILE'] = prev_env
            if prev_key is None:
                os.environ.pop('PYPTO_PROVIDER_API_KEY', None)
            else:
                os.environ['PYPTO_PROVIDER_API_KEY'] = prev_key
        sanitized = _sanitized_provider_config(configured)
        if baseline_provider is None:
            baseline_provider = sanitized
        else:
            assert sanitized == baseline_provider, f'provider mismatch in {mode_id}'


def test_core_2x2_instructions_prompts_and_component_bytes():
    instructions_bytes = (MODES_DIR / 'basic/instructions.md').read_bytes()
    for mode_id in CORE_FOUR:
        assert (MODES_DIR / mode_id / 'instructions.md').read_bytes() == instructions_bytes

    instructions = instructions_bytes.decode()
    experiment = {'case': 'fixture.case'}
    record = {'budget': {'max_hardware_actions': 12}}
    case = {'module': 'candidate.py', 'entry': 'entry'}
    wiki_index = '/session/workspaces/worker_000/.mode_resources/pypto_wiki/INDEX.md'

    p_basic = importlib.import_module('modes.basic.prompt').make_prompt(experiment, record, case, instructions)
    p_wiki = importlib.import_module('modes.basic_wiki.prompt').make_prompt(experiment, record, case, instructions, wiki_index)
    p_tool = importlib.import_module('modes.basic_tool.prompt').make_prompt(experiment, record, case, instructions)
    p_wiki_tool = importlib.import_module('modes.basic_wiki-tool.prompt').make_prompt(experiment, record, case, instructions, wiki_index)

    w_block = f'Read-only optimization reference: `{wiki_index}`. Read or search it as needed.\n'
    assert p_wiki == p_basic + '\n' + w_block
    assert p_tool.startswith(p_basic + '\n')
    t_block = p_tool[len(p_basic) + 1:]
    assert t_block.startswith('Nine read-only PTOAnalyzer tools are available as needed:')
    assert len(t_block.splitlines()) == 9
    assert p_tool == p_basic + '\n' + t_block
    assert p_wiki_tool == p_basic + '\n' + w_block + t_block

    assert (MODES_DIR / 'basic_wiki/resources.py').read_bytes() == (MODES_DIR / 'basic_wiki-tool/resources.py').read_bytes()

    tool_dir = MODES_DIR / 'basic_tool'
    wiki_tool_dir = MODES_DIR / 'basic_wiki-tool'
    for rel in ('analyzer_manifest.json', 'analyzer_adapter.py', 'tools.py', 'bridge/pi_analyzer.ts'):
        assert (tool_dir / rel).read_bytes() == (wiki_tool_dir / rel).read_bytes(), rel
    manifest = json.loads((wiki_tool_dir / 'analyzer_manifest.json').read_text())
    tool_py = sorted(str(p.relative_to(tool_dir / 'pto_analyzer'))
                     for p in (tool_dir / 'pto_analyzer').rglob('*.py'))
    wiki_tool_py = sorted(str(p.relative_to(wiki_tool_dir / 'pto_analyzer'))
                          for p in (wiki_tool_dir / 'pto_analyzer').rglob('*.py'))
    assert tool_py == wiki_tool_py == sorted(manifest['files'])
    for rel in tool_py:
        assert (tool_dir / 'pto_analyzer' / rel).read_bytes() == (wiki_tool_dir / 'pto_analyzer' / rel).read_bytes(), rel


def test_four_modes_prepare_collect_matrix_and_wiki_hash_identity(tmp_path, monkeypatch):
    wiki_repo = tmp_path / 'fake_repo'
    wiki_src = wiki_repo / 'pto_wiki/pypto_wiki'
    (wiki_src / 'topics').mkdir(parents=True)
    (wiki_src / 'INDEX.md').write_text('# PyPTO Wiki\n')
    (wiki_src / 'topics/tile.md').write_text('Tile notes\n')

    expected_matrix = {
        'basic': {
            'prepare_records': BASE_PREPARE_RECORDS,
            'prepare_archives': {'agent_configuration'},
            'collect_records': {'agent/session.json'},
            'collect_archives': {'agent_native_archive', 'agent_events_archive'},
            'has_wiki': False,
            'extra_files': (),
        },
        'basic_wiki': {
            'prepare_records': BASE_PREPARE_RECORDS | {'method/wiki.json'},
            'prepare_archives': {'agent_configuration', 'wiki_resources'},
            'collect_records': {'agent/session.json', 'method/wiki_verification.json'},
            'collect_archives': {'agent_native_archive', 'agent_events_archive'},
            'has_wiki': True,
            'extra_files': (),
        },
        'basic_tool': {
            'prepare_records': BASE_PREPARE_RECORDS | {'method/analyzer_identity.json'},
            'prepare_archives': {'agent_configuration', 'analyzer_extension', 'analyzer_specifications'},
            'collect_records': {'agent/session.json'},
            'collect_archives': {'agent_native_archive', 'agent_events_archive',
                                 'analyzer_calls', 'analyzer_registration'},
            'has_wiki': False,
            'extra_files': ('method/analyzer_calls/c1/request.json', 'method/analyzer_registration.json'),
        },
        'basic_wiki-tool': {
            'prepare_records': BASE_PREPARE_RECORDS | {'method/wiki.json', 'method/analyzer_identity.json'},
            'prepare_archives': {'agent_configuration', 'wiki_resources',
                                 'analyzer_extension', 'analyzer_specifications'},
            'collect_records': {'agent/session.json', 'method/wiki_verification.json'},
            'collect_archives': {'agent_native_archive', 'agent_events_archive',
                                 'analyzer_calls', 'analyzer_registration'},
            'has_wiki': True,
            'extra_files': ('method/analyzer_calls/c1/request.json', 'method/analyzer_registration.json'),
        },
    }

    wiki_digests = {}
    try:
        for mode_id, spec in expected_matrix.items():
            runner = _import_runner(mode_id)
            run_root = tmp_path / mode_id / 'session'
            workspace = run_root / 'workspaces/worker_000'
            (workspace / 'candidate').mkdir(parents=True)
            (workspace / '.benchmark_context').mkdir()
            profile = {'backend': 'pi', 'argv': ['pi', '{prompt}'], 'sha256': 'profile-hash'}
            request = {
                'experiment': {'mode': mode_id, 'case': 'fixture.case',
                               'optimizer': {'backend': 'pi', 'profile': 'default'}},
                'context': {'session_root': str(run_root), 'workspace': str(workspace),
                            'case': {'case_id': 'fixture.case', 'module': 'candidate.py', 'entry': 'entry'},
                            'budget': {'max_hardware_actions': 10}},
                'preflight': {'profile': profile, 'backend': {'backend': 'pi'}},
                'started': '2026-11-30T00:00:00Z', 'close_reason': 'agent_exited',
            }

            if hasattr(runner, 'ROOT'):
                monkeypatch.setattr(runner, 'ROOT', wiki_repo)
            monkeypatch.setattr(runner.provider, 'prepare', lambda p, *a, **k: p)
            monkeypatch.setattr(runner.isolation, 'enabled', lambda: False)
            monkeypatch.setattr(runner.provenance, 'freeze_agent', lambda *a, **k: {'frozen': True})
            monkeypatch.setattr(runner, 'render', lambda p, w, r, prompt: (['pi', prompt], {}))
            if hasattr(runner, 'grp'):
                monkeypatch.setattr(runner.grp, 'getgrnam', lambda name: SimpleNamespace(gr_gid=0))
            monkeypatch.setattr(runner.os, 'chown', lambda *a: None)
            if hasattr(runner, 'resources'):
                monkeypatch.setattr(runner.resources.grp, 'getgrnam', lambda name: SimpleNamespace(gr_gid=0))
                monkeypatch.setattr(runner.resources.os, 'chown', lambda *a: None)

            prepared = runner.prepare(request)
            assert set(prepared['records']) == spec['prepare_records'], mode_id
            assert set(prepared['archives']) == spec['prepare_archives'], mode_id

            assert (workspace / '.mode_resources/pypto_wiki/INDEX.md').is_file() is spec['has_wiki'], mode_id
            if not spec['has_wiki']:
                assert not (workspace / '.mode_resources/pypto_wiki').exists()
                assert not (run_root / 'method/resources/pypto_wiki').exists()
                assert 'method/wiki.json' not in prepared['records']
            else:
                wiki_digests[mode_id] = prepared['records']['method/wiki.json']['content_sha256']

            for name, value in prepared['records'].items():
                path = run_root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value if isinstance(value, str) else json.dumps(value))
            (run_root / 'agent/native').mkdir(parents=True, exist_ok=True)
            (run_root / 'agent/native/s.jsonl').write_text('{}\n')
            (run_root / 'agent/events.jsonl').write_text('{}\n')
            for rel in spec['extra_files']:
                path = run_root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({'tool_call_id': 'c1', 'name': 'test', 'arguments': {}}))

            monkeypatch.setattr(runner.recording, 'collect', lambda *a, **k: {'status': 'recorded'})
            collected = runner.collect(request)
            assert set(collected['records']) == spec['collect_records'], mode_id
            assert set(collected['archives']) == spec['collect_archives'], mode_id
            assert collected['recording']['status'] == 'recorded', mode_id
            assert not (set(prepared['archives']) & set(collected['archives'])), mode_id

        assert set(wiki_digests) == set(WIKI_MODES)
        assert len(set(wiki_digests.values())) == 1
    finally:
        for mode_id in CORE_FOUR:
            _make_writable(tmp_path / mode_id)
