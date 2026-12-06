<!-- lp:generated:start -->
# Status pages (public packs): pack index

Space `status-pages-public` · category enterprise · visibility public-approved · owner waleed

## enterprise

### incident-log-and-uptime 1.0.0

Log incidents, compute monthly uptime per service and render a static status page

Goal: Log incidents, compute monthly uptime per service and render a static status page. Our reference flow (`code/refflow.py`, stdlib sqlite) proves the records, allowed moves, numbers and export; the same rules carry over to the self-hosted app.

- path: `incident-log-and-uptime/`
- keys: none
- tools: python3, docker
- tested with: claude-opus-4
- checks: L2 test-verified · 2/2 via stdlib-reference · reliability 7/7

### upptime-github-status 1.0.0

Publish a free status page with Upptime (GitHub Actions + GitHub Pages)

Goal: Publish a free status page with Upptime (GitHub Actions + GitHub Pages).

- path: `upptime-github-status/`
- keys: none
- tools: gh
- tested with: claude-opus-4
- checks: L2 test-verified · 2/2 via github-actions · reliability 7/7
<!-- lp:generated:end -->
