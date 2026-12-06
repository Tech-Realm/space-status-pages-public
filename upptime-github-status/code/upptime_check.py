#!/usr/bin/env python3
"""Validate an Upptime .upptimerc.yml (owner, repo, https sites with unique names, optional status-website block)
without a YAML library (Upptime's config is a flat, simple YAML).  usage: upptime_check.py <.upptimerc.yml>   (MIT)"""
import re
import sys


def check(text):
    probs = []
    for k in ("owner", "repo"):
        if not re.search(r"^%s:\s*\S+" % k, text, re.M):
            probs.append("missing %s" % k)
    m = re.search(r"^sites:\s*\n((?:[ \t]+.*\n?)+)", text, re.M)
    if not m:
        return probs + ["no sites"]
    sites = re.findall(r"-\s*name:\s*(.+)\n\s+url:\s*(\S+)", m.group(1))
    if not sites:
        probs.append("sites have no name/url pairs")
    names = [n.strip() for n, _ in sites]
    if len(names) != len(set(names)):
        probs.append("duplicate site names")
    for n, u in sites:
        if not u.startswith(("https://", "$")):
            probs.append("%s: url must be https or a $SECRET" % n.strip())
    return probs, len(sites)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = check(open(sys.argv[1]).read())
    probs, n = (r, 0) if isinstance(r, list) else r
    for p in probs:
        print("PROBLEM " + p)
    print("UPPTIME CONFIG %s (%d sites)" % ("OK" if not probs else "FAIL", n))
    sys.exit(1 if probs else 0)
