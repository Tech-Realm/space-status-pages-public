# upptime-github-status

## Goal

Publish a free status page with Upptime (GitHub Actions + GitHub Pages).

## Steps

1. Create the repo from the template (`gh repo create ... --template upptime/upptime`).
2. Replace its `.upptimerc.yml` with ours (owner, repo, sites, status-website).
3. Validate: `python3 code/upptime_check.py code/.upptimerc.yml`.
4. Add the GH_PAT secret the Upptime docs ask for; enable Pages.
5. Core flow: Actions run every 5 min; the Pages site lists each site with uptime and response time history.

## Edge cases

- Checks run from GitHub's network, not ours; internal URLs need a $SECRET and a public endpoint.
- Scheduled workflows pause after 60 days without commits on public repos.

## Don'ts

- Don't put internal admin URLs in plain text; use repository secrets.

## Check

`lp pack check status-pages/upptime-github-status` runs outcome/checks.yaml.
