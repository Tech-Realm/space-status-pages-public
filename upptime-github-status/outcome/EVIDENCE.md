# Evidence: upptime-github-status

Recorded by `lp pack check` in the TechRealm sandbox (lp 1.0.7). Re-run it yourself: `logicpacks pack check upptime-github-status`.

## Checks

```yaml
checks:
  - {"name": "config", "run": "python3 code/upptime_check.py code/.upptimerc.yml", "expect_stdout": "UPPTIME CONFIG OK"}
  - {"name": "template-pinned", "run": "curl -fsSL https://raw.githubusercontent.com/upptime/upptime/v2.0.0/.upptimerc.yml | grep -c '^sites:'", "expect_stdout": "1", "network": true}
rubric:
  - "The outcome works for a real user: Publish a free status page with Upptime (GitHub Actions + GitHub Pages)"
```

## Version 1.0.0: 7 of 7 recorded runs passed

| when | route | inputs | env | result | secs |
|---|---|---|---|---|---|
| 2026-12-04T00:29:58 | github-actions | default | darwin-a8f040c2 | PASS | 0.51 |
| 2026-12-04T18:00:46 | github-actions | default | darwin-a8f040c2 | PASS | 0.78 |
| 2026-12-04T18:00:46 | github-actions | default | darwin-a8f040c2 | PASS | 0.72 |
| 2026-12-04T18:00:47 | github-actions | default | darwin-a8f040c2 | PASS | 0.37 |
| 2026-12-04T18:13:46 | github-actions | default | darwin-a8f040c2 | PASS | 0.59 |
| 2026-12-04T18:13:47 | github-actions | default | darwin-a8f040c2 | PASS | 0.35 |
| 2026-12-04T18:13:47 | github-actions | default | darwin-a8f040c2 | PASS | 0.31 |

