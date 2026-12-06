# incident-log-and-uptime

## Goal

Log incidents, compute monthly uptime per service and render a static status page. Our reference flow (`code/refflow.py`, stdlib sqlite) proves the records, allowed moves, numbers and export; the same rules carry over to the self-hosted app.

## Steps

1. Log each incident: service, impact (degraded, partial, major, maintenance), start, resolve, status updates.
2. Monthly uptime = window minus partial/major outage time (degraded and maintenance don't count).
3. Render `status.html` (static) and publish it on Cloudflare Pages next to the product.

## Edge cases

- Open incidents count until the end of the window.
- Overlapping incidents on one service are counted twice; merge them first.

## Don'ts

- Don't backdate resolutions.

## Check

`lp pack check status-pages/incident-log-and-uptime` runs outcome/checks.yaml.
