#!/usr/bin/env python3
"""refflow: a tiny stdlib (sqlite3) reference flow for template packs.

It models the core record of a product (ticket, booking, issue, incident, event ...) from code/schema.json and runs a
scenario (outcome/fixtures/scenario.json): create records, list them, move them through allowed states, export CSV/JSON,
and compute the domain numbers the real product shows (SLA breaches, NPS, uptime %, funnel, leave balance, burndown).
Use it to prove the flow and the numbers before (or next to) the self-hosted upstream app.

usage:
  refflow.py scenario <schema.json> <scenario.json> [--out DIR]   run every step, assert expectations, print FLOW OK
  refflow.py create   <schema.json> <db> '<json>'                 create one record, print its id
  refflow.py list     <schema.json> <db> [field=value ...]        list records as JSON
  refflow.py move     <schema.json> <db> <id> <state>             change state (only along allowed transitions)
  refflow.py export   <schema.json> <db> csv|json <out>           export all records
MIT, our own code.
"""
import csv
import datetime as dt
import json
import os
import sqlite3
import sys


class FlowError(Exception):
    pass


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ts(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).replace(tzinfo=None)


class Store:
    def __init__(self, schema, db=":memory:"):
        self.s = schema
        self.c = sqlite3.connect(db)
        self.c.row_factory = sqlite3.Row
        self.fields = schema["fields"]
        cols = ", ".join('"%s" TEXT' % k for k in self.fields)
        self.c.execute('CREATE TABLE IF NOT EXISTS rec (id TEXT PRIMARY KEY, seq INTEGER, %s)' % cols)
        self.c.execute("CREATE TABLE IF NOT EXISTS audit (at TEXT, rec TEXT, action TEXT, detail TEXT)")

    # -- validation
    def _check(self, rec):
        for k, f in self.fields.items():
            v = rec.get(k)
            if v in (None, "") and "default" in f:
                rec[k] = v = f["default"]
            if f.get("required") and v in (None, ""):
                raise FlowError("missing required field %s" % k)
            if v not in (None, "") and f.get("enum") and v not in f["enum"]:
                raise FlowError("%s=%r not in %s" % (k, v, f["enum"]))
            if v not in (None, "") and f.get("type") == "number":
                try:
                    x = float(v)
                except ValueError:
                    raise FlowError("%s=%r is not a number" % (k, v))
                if "min" in f and x < f["min"]:
                    raise FlowError("%s=%s below min %s" % (k, v, f["min"]))
                if "max" in f and x > f["max"]:
                    raise FlowError("%s=%s above max %s" % (k, v, f["max"]))
            if v not in (None, "") and f.get("type") == "datetime":
                try:
                    ts(v)
                except ValueError:
                    raise FlowError("%s=%r is not a date/time" % (k, v))
            if v not in (None, "") and f.get("type") == "email" and "@" not in str(v):
                raise FlowError("%s is not an email" % k)
        for expr in self.s.get("asserts", []):
            env = {k: float(rec[k]) for k, f in self.fields.items() if f.get("type") == "number" and rec.get(k) not in (None, "")}
            if not eval(expr, {"__builtins__": {}, "abs": abs}, env):  # our own schema expressions, numbers only
                raise FlowError("assert failed: %s" % expr)
        extra = set(rec) - set(self.fields)
        if extra:
            raise FlowError("unknown field(s) %s" % sorted(extra))
        rule = self.s.get("no_overlap")
        if rule:
            st = self.s.get("state_field")
            live = [r for r in self.all() if r[rule["resource"]] == rec.get(rule["resource"])
                    and (not st or r[st] not in rule.get("ignore_states", []))]
            a0, a1 = ts(rec[rule["start"]]), ts(rec[rule["end"]])
            if a1 <= a0:
                raise FlowError("end must be after start")
            for r in live:
                if a0 < ts(r[rule["end"]]) and ts(r[rule["start"]]) < a1:
                    raise FlowError("overlaps %s" % r["id"])
        uniq = self.s.get("unique")
        if uniq:
            for r in self.all():
                if all(str(r[u]) == str(rec.get(u)) for u in uniq):
                    raise FlowError("duplicate %s" % "+".join(uniq))

    def create(self, rec):
        rec = dict(rec)
        self._check(rec)
        seq = (self.c.execute("SELECT COALESCE(MAX(seq),0)+1 FROM rec").fetchone()[0])
        rid = "%s-%04d" % (self.s.get("id_prefix", "REC"), seq)
        cols = ["id", "seq"] + list(self.fields)
        vals = [rid, seq] + [None if rec.get(k) is None else str(rec.get(k)) for k in self.fields]
        self.c.execute("INSERT INTO rec (%s) VALUES (%s)" % (", ".join('"%s"' % x for x in cols), ", ".join("?" * len(cols))), vals)
        self.c.execute("INSERT INTO audit VALUES (?,?,?,?)", (dt.datetime.now().isoformat(), rid, "create", ""))
        self.c.commit()
        return rid

    def all(self, **where):
        rows = [dict(r) for r in self.c.execute("SELECT * FROM rec ORDER BY seq")]
        for r in rows:
            r.pop("seq", None)
        return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in where.items())]

    def get(self, rid):
        r = self.all(id=rid)
        if not r:
            raise FlowError("no record %s" % rid)
        return r[0]

    def move(self, rid, state, **set_fields):
        st = self.s["state_field"]
        cur = self.get(rid)[st]
        allowed = self.s.get("transitions", {}).get(cur, [])
        if state not in allowed:
            raise FlowError("%s: %s -> %s not allowed (allowed: %s)" % (rid, cur, state, allowed))
        self.c.execute('UPDATE rec SET "%s"=? WHERE id=?' % st, (state, rid))
        for k, v in set_fields.items():
            if k not in self.fields:
                raise FlowError("unknown field %s" % k)
            self.c.execute('UPDATE rec SET "%s"=? WHERE id=?' % k, (str(v), rid))
        self.c.execute("INSERT INTO audit VALUES (?,?,?,?)", (dt.datetime.now().isoformat(), rid, "move", "%s->%s" % (cur, state)))
        self.c.commit()

    def update(self, rid, **set_fields):
        rec = self.get(rid)
        rec.update({k: str(v) for k, v in set_fields.items()})
        rec.pop("id")
        for k, v in set_fields.items():
            f = self.fields.get(k)
            if f is None:
                raise FlowError("unknown field %s" % k)
            if f.get("enum") and v not in f["enum"]:
                raise FlowError("%s=%r not in %s" % (k, v, f["enum"]))
            self.c.execute('UPDATE rec SET "%s"=? WHERE id=?' % k, (str(v), rid))
        self.c.commit()

    def export(self, fmt, out):
        rows = self.all()
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        if fmt == "csv":
            with open(out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["id"] + list(self.fields))
                w.writeheader()
                w.writerows(rows)
        else:
            with open(out, "w", encoding="utf-8") as f:
                json.dump(rows, f, indent=1)
        return len(rows)


# ---------------------------------------------------------------- domain numbers
def m_sla_breaches(st, a):
    """tickets past their first-response target (hours by priority) and still without first_response_at"""
    now = ts(a["now"])
    out = []
    for r in st.all():
        if r.get(a.get("state_field", "status")) in a.get("closed", ["closed"]):
            continue
        hrs = a["targets"][r["priority"]]
        due = ts(r["created_at"]) + dt.timedelta(hours=hrs)
        responded = r.get("first_response_at")
        if (responded and ts(responded) > due) or (not responded and now > due):
            out.append(r["id"])
    return {"breached": out}


def m_nps(st, a):
    sc = [int(float(r[a.get("field", "score")])) for r in st.all()]
    pro = sum(1 for s in sc if s >= 9)
    det = sum(1 for s in sc if s <= 6)
    return {"responses": len(sc), "nps": round(100.0 * (pro - det) / len(sc)) if sc else None}


def m_average(st, a):
    v = [float(r[a["field"]]) for r in st.all(**a.get("where", {}))]
    return {"average": round(sum(v) / len(v), 2) if v else None, "n": len(v)}


def m_uptime(st, a):
    """uptime % per service over a window from outage records (start/end; open outages run to window end)"""
    w0, w1 = ts(a["from"]), ts(a["to"])
    total = (w1 - w0).total_seconds()
    res = {}
    for svc in a["services"]:
        down = 0.0
        for r in st.all(service=svc):
            if r.get("impact") not in a.get("counts_as_down", ["major_outage", "partial_outage"]):
                continue
            s0 = max(ts(r["started_at"]), w0)
            s1 = min(ts(r["resolved_at"]) if r.get("resolved_at") else w1, w1)
            down += max(0.0, (s1 - s0).total_seconds())
        res[svc] = round(100.0 * (total - down) / total, 3)
    return {"uptime_pct": res}


def m_funnel(st, a):
    """distinct users reaching each step in order (a later step counts only after the earlier one)"""
    steps = a["steps"]
    by_user = {}
    for r in st.all():
        by_user.setdefault(r["user_id"], []).append((ts(r["at"]), r["event"]))
    counts = [0] * len(steps)
    for evs in by_user.values():
        evs.sort()
        i, last = 0, None
        for t, e in evs:
            if i < len(steps) and e == steps[i] and (last is None or t >= last):
                counts[i] += 1
                i, last = i + 1, t
    return {"funnel": dict(zip(steps, counts))}


def m_retention(st, a):
    """share of users active on day 0 who came back on day N"""
    first, active = {}, {}
    for r in st.all():
        d = ts(r["at"]).date()
        first[r["user_id"]] = min(first.get(r["user_id"], d), d)
        active.setdefault(r["user_id"], set()).add(d)
    n = int(a["day"])
    base = list(first)
    back = [u for u in base if first[u] + dt.timedelta(days=n) in active[u]]
    return {"cohort": len(base), "returned": len(back), "retention_pct": round(100.0 * len(back) / len(base), 1) if base else None}


def m_leave_balance(st, a):
    used = {}
    for r in st.all(status="approved"):
        used[r["employee"]] = used.get(r["employee"], 0) + float(r["days"])
    return {"balance": {e: a["allowance"] - used.get(e, 0) for e in a["employees"]}}


def m_burndown(st, a):
    """remaining story points at the end of each day of the sprint"""
    d0, d1 = ts(a["start"]).date(), ts(a["end"]).date()
    pts = [(float(r["points"]), ts(r["done_at"]).date() if r.get("done_at") else None) for r in st.all()]
    out, d = {}, d0
    while d <= d1:
        out[d.isoformat()] = sum(p for p, dd in pts if dd is None or dd > d)
        d += dt.timedelta(days=1)
    return {"remaining": out}


def m_rollup(st, a):
    out = {}
    for r in st.all(**a.get("where", {})):
        k = r[a["by"]]
        out[k] = out.get(k, 0) + (float(r[a["sum"]]) if a.get("sum") else 1)
    return {"rollup": out}


def m_checklist(st, a):
    """per owner: done/total of checklist items"""
    out = {}
    for r in st.all():
        o = out.setdefault(r[a.get("by", "employee")], [0, 0])
        o[1] += 1
        o[0] += 1 if r["status"] == "done" else 0
    return {"progress": {k: "%d/%d" % tuple(v) for k, v in out.items()}}


def m_ics(st, a):
    """write confirmed bookings as an iCalendar file and return the event count"""
    rows = st.all(**a.get("where", {}))
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//lp//refflow//EN"]
    for r in rows:
        L += ["BEGIN:VEVENT", "UID:%s@refflow" % r["id"],
              "DTSTART:%s" % ts(r["start"]).strftime("%Y%m%dT%H%M%SZ"), "DTEND:%s" % ts(r["end"]).strftime("%Y%m%dT%H%M%SZ"),
              "SUMMARY:%s" % r.get("title", r["id"]), "END:VEVENT"]
    L.append("END:VCALENDAR")
    os.makedirs(os.path.dirname(os.path.abspath(a["out"])), exist_ok=True)
    with open(a["out"], "w", newline="") as f:
        f.write("\r\n".join(L) + "\r\n")
    return {"events": len(rows)}


def m_search(st, a):
    q = a["q"].lower()
    hits = [r["id"] for r in st.all() if any(q in str(r.get(f) or "").lower() for f in a["fields"])]
    return {"hits": hits}


def m_static_status(st, a):
    """render a static status page (HTML) from open incidents + uptime"""
    up = m_uptime(st, a)["uptime_pct"]
    open_inc = [r for r in st.all() if not r.get("resolved_at")]
    rows = "".join("<tr><td>%s</td><td>%s%%</td><td>%s</td></tr>" % (s, up[s], "incident" if any(r["service"] == s for r in open_inc) else "operational")
                   for s in a["services"])
    html = "<!doctype html><meta charset=utf-8><title>Status</title><h1>Status</h1><table>%s</table>" % rows
    os.makedirs(os.path.dirname(os.path.abspath(a["out"])), exist_ok=True)
    open(a["out"], "w").write(html)
    return {"open_incidents": len(open_inc), "page_bytes": len(html)}


METRICS = {k[2:]: v for k, v in globals().items() if k.startswith("m_")}


# ---------------------------------------------------------------- scenario
def _sub(x, ids):
    if isinstance(x, str) and x.startswith("$"):
        return ids[x[1:]]
    if isinstance(x, dict):
        return {k: _sub(v, ids) for k, v in x.items()}
    if isinstance(x, list):
        return [_sub(v, ids) for v in x]
    return x


def _expect(got, exp, where):
    for k, v in exp.items():
        if k not in got:
            raise FlowError("%s: result lacks %s (got %s)" % (where, k, got))
        if got[k] != v:
            raise FlowError("%s: %s = %r, expected %r" % (where, k, got[k], v))


def scenario(schema_p, scen_p, out="outcome/out"):
    sc = load(schema_p)
    st = Store(sc)
    ids = {}
    steps = load(scen_p)["steps"]
    for i, step in enumerate(steps, 1):
        step = _sub(step, ids)
        op, where = step["op"], "step %d (%s)" % (i, step.get("op"))
        try:
            if op == "create":
                rid = st.create(step["record"])
                if step.get("as"):
                    ids[step["as"]] = rid
                res = {"id": rid}
            elif op == "list":
                rows = st.all(**step.get("where", {}))
                res = {"count": len(rows), "ids": [r["id"] for r in rows]}
            elif op == "move":
                st.move(step["id"], step["to"], **step.get("set", {}))
                res = {"state": st.get(step["id"])[sc["state_field"]]}
            elif op == "update":
                st.update(step["id"], **step["set"])
                res = {"ok": True}
            elif op == "export":
                p = os.path.join(out, step["file"])
                n = st.export(step["format"], p)
                back = list(csv.DictReader(open(p, encoding="utf-8"))) if step["format"] == "csv" else load(p)
                res = {"rows": n, "read_back": len(back)}
            elif op == "metric":
                a = dict(step.get("args", {}))
                if "out" in a:
                    a["out"] = os.path.join(out, a["out"])
                res = METRICS[step["name"]](st, a)
            else:
                raise FlowError("unknown op %s" % op)
            if step.get("expect_error"):
                raise FlowError("%s: expected an error (%s) but it worked" % (where, step["expect_error"]))
        except FlowError as e:
            if step.get("expect_error") and step["expect_error"] in str(e):
                print("ok   %s rejected as expected: %s" % (where, e))
                continue
            raise
        _expect(res, step.get("expect", {}), where)
        print("ok   %s %s" % (where, json.dumps(res, sort_keys=True)[:160]))
    print("FLOW OK %d steps" % len(steps))


def main(a):
    if len(a) < 3:
        sys.exit(__doc__)
    cmd = a[0]
    try:
        if cmd == "scenario":
            out = a[a.index("--out") + 1] if "--out" in a else "outcome/out"
            scenario(a[1], a[2], out)
            return
        st = Store(load(a[1]), a[2])
        if cmd == "create":
            print(st.create(json.loads(a[3])))
        elif cmd == "list":
            print(json.dumps(st.all(**dict(x.split("=", 1) for x in a[3:])), indent=1))
        elif cmd == "move":
            st.move(a[3], a[4])
        elif cmd == "export":
            print(st.export(a[3], a[4]))
        else:
            sys.exit(__doc__)
    except FlowError as e:
        sys.exit("FLOW FAIL: %s" % e)


if __name__ == "__main__":
    main(sys.argv[1:])
