# Evidence: incident-log-and-uptime

Recorded by `lp pack check` in the TechRealm sandbox (lp 1.0.7). Re-run it yourself: `logicpacks pack check incident-log-and-uptime`.

## Checks

```yaml
checks:
  - {"name": "reference-flow", "run": "python3 code/refflow.py scenario code/schema.json outcome/fixtures/scenario.json --out outcome/out", "expect_stdout": "FLOW OK"}
  - {"name": "export-readable", "run": "python3 -c \"import glob,os;fs=glob.glob('outcome/out/*.csv')+glob.glob('outcome/out/*.json');assert fs and all(os.path.getsize(f)>20 for f in fs);print('EXPORTS',len(fs))\"", "expect_regex": "EXPORTS [1-9]"}
rubric:
  - "The outcome works for a real user: Log incidents, compute monthly uptime per service and render a static status page"
```

## Version 1.0.0: 7 of 7 recorded runs passed

| when | route | inputs | env | result | secs |
|---|---|---|---|---|---|
| 2026-12-04T00:29:58 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.16 |
| 2026-12-04T18:00:44 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.33 |
| 2026-12-04T18:00:44 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.31 |
| 2026-12-04T18:00:44 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.31 |
| 2026-12-04T18:17:47 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.58 |
| 2026-12-04T18:17:47 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.87 |
| 2026-12-04T18:17:48 | stdlib-reference | default | darwin-a8f040c2 | PASS | 0.73 |

## Inputs (fixtures)

- `outcome/fixtures/scenario.json`

