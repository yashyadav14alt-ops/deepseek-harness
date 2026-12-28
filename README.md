# DeepSeek Harness

[![CI](https://github.com/yashc/deepseek-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/yashc/deepseek-harness/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

Eval and smoke-test harness for DeepSeek-powered agents/apps. Stdlib-only Python, safe by default: **no network calls unless you pass `--send`**, and then only to the provider URL in your spec file.

## Quickstart

```bash
pip install .
export DEEPSEEK_API_KEY=sk-...          # PowerShell: $env:DEEPSEEK_API_KEY="sk-..."
deepseek-harness run examples/spec.json --dry-run
deepseek-harness run examples/spec.json --send --format console --fail-on high
deepseek-harness check
deepseek-harness pro
```

Spec format: see [`examples/spec.json`](examples/spec.json). Checks: DH001 required keyword missing, DH002 forbidden keyword present, DH003 empty/short response, DH004 response too long, DH005 error/timeout/non-200. Score 0-100, grade A-F. Exit codes: `0` pass, `1` findings at/above `--fail-on`, `2` usage/refusal.

## Commands

```bash
# dry-run: lists cases, makes no requests, exits 0
deepseek-harness run examples/spec.json --dry-run

# send: real requests to the spec provider only; exit 1 if a finding >= high
deepseek-harness run examples/spec.json --send --format json -o report.json --fail-on high --timeout 30

# without --send/--dry-run: refuses (stderr, exit 2)
deepseek-harness run examples/spec.json

# check environment (no network unless --send; even then, no paid call is made)
deepseek-harness check
deepseek-harness check --send

# Free vs Pro + license activation instructions (no network)
deepseek-harness pro
```

Formats: `console` (ASCII-safe), `json`, `markdown`, `html` (escaped), `sarif`.

Local smoke test without a real key: run `python examples/mock_server.py`, point a copy of the spec's `provider.base_url` at `http://127.0.0.1:8799`, then `--send`.

## Free vs Pro

| | Free (MIT) | Pro (Insane) |
|---|---|---|
| `run` / `check` / `pro` CLI | Yes | Yes |
| Checks DH001-DH005, score/grade | Yes | Yes |
| Reports: console/json/markdown/html/sarif | Yes | Yes |
| Extended checks & integrations | — | Yes |
| Priority support | — | Yes |

Activate Pro by setting `DEEPSEEK_HARNESS_LICENSE_KEY=<your-key>` or writing the key to `~/.config/deepseek-harness/license.key`, then run `deepseek-harness pro` to confirm.

## Safety

- Default is no network. Requests are sent only with `--send`, only to the `provider.base_url` in your spec.
- `check` (even with `--send`) makes no paid API call — it only reports readiness.
- Keep `DEEPSEEK_API_KEY` in your environment; never commit it.

## License

MIT — see [LICENSE](LICENSE). Pro features are covered by a separate Pro license.


## Free models / providers

```powershell
python -m deepseek_harness models
python -m deepseek_harness run examples/free_ollama_spec.json --dry-run
# Local free (Ollama, no API key):
ollama pull llama3.2
python -m deepseek_harness run examples/free_ollama_spec.json --preset ollama --send
# Other free tiers (key in env): --preset openrouter-free / --preset groq / --preset deepseek-reasoner
```

Presets: `deepseek`, `deepseek-reasoner`, `ollama` (llama3.2/qwen2.5/deepseek-r1/mistral/phi3 local), `openrouter-free`, `groq`. No API keys are bundled.
