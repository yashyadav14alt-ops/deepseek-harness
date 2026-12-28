# DeepSeek Harness MVP

Separate tool: eval + smoke-test harness for DeepSeek-powered agents/apps.

## CLI
- `deepseek-harness run spec.json [--dry-run|--send] [--format console|json|markdown|html|sarif] [-o FILE] [--fail-on high]`
- `deepseek-harness check` — verify env (DEEPSEEK_API_KEY present?) without calling network unless --send
- Default: no network without --send. --dry-run lists cases.

## Spec
```json
{
  "name": "my-agent",
  "provider": {"base_url": "https://api.deepseek.com", "model": "deepseek-chat", "api_key_env": "DEEPSEEK_API_KEY"},
  "cases": [
    {"id": "hello", "prompt": "Say hello in one line.", "expect_contains": ["hello"], "severity": "high"}
  ]
}
```

## Checks
- DH001 required keyword missing
- DH002 forbidden keyword present
- DH003 empty/short response
- DH004 response too long (verbosity)
- DH005 error / timeout / non-200
Score 0-100, grade A-F. Exit 0 pass / 1 findings>=threshold / 2 usage.
Stdlib only. Only calls provider URL in spec when --send.
