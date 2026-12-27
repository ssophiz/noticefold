"""Build a portable, read-only review of two local Future AGI runs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKIP = {"intakeTrace", "ruleTrace"}


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        # Windows uses a loopback socket pair to wake its asyncio event loop.
        dest = args[0] if event == "socket.getaddrinfo" else args[1][0]
        if dest not in {"127.0.0.1", "::1", "localhost", None}:
            raise PermissionError("Review generation runs offline")


def make_records():
    import study
    from audit_lane import case, PROGRAM, DAY
    import bench
    import agent

    grouped = study.inputs()
    recorded = study.read("study.json")
    why = {q["id"] + "-" + lang: q["why"] for q in study.read("blind.json")
           for lang in ("en", "ko")}
    why.update({q["id"]: q["reason"] for q in study.read("paired.json")})
    rows = []
    for name, fixture in grouped.items():
        for raw, stored in zip(fixture, recorded[name]["rows"], strict=True):
            r = case(raw, trace=True)
            for k in study.VERSIONS:
                pruned = {i: v for i, v in r[k].items() if i not in SKIP}
                if stored[k] != pruned or not r[k]["intakeTrace"]:
                    raise ValueError("Trace replay differs on " + r["id"])
                if bool(r[k]["ruleTrace"]) != bool(r[k]["lookups"]):
                    raise ValueError("Missing rule trace on " + r["id"])
            if any(stored[k] != v for k, v in raw.items()):
                raise ValueError("Changed question " + r["id"])
            if name == "blind" or r["id"].startswith("P17-"):
                rows.append(dict(**r, why=why[r["id"]]))
    subset = [r for r in rows if r["id"].startswith("B")]
    counts = recorded["blind"]["summary"]
    for k in study.VERSIONS:
        if study.totals(subset, k) != counts[k]:
            raise ValueError("Summary mismatch")
    if len(rows) != 98 or PROGRAM != "repair" or DAY != "2026-12-19":
        raise ValueError("This viewer covers only the locked exercise")
    documents = [n for n in json.loads((ROOT / "notices.json").read_bytes())
                 if n["program"] == PROGRAM and n["effective"] <= DAY]
    return dict(rows=rows, counts=counts, register=documents,
                trace=agent.ENGINE, grade=bench.EVAL_ENGINE)


def main():
    sys.addaudithook(offline)
    bundle = make_records()
    path = ROOT / "evidence" / "desk.template.html"
    source = path.read_text(encoding="utf8")
    if source.count("@@REPLAYS@@") != 1:
        raise ValueError("Wrong HTML template")
    payload = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
    review = source.replace("@@REPLAYS@@", payload.replace("<", r"\u003c"))
    (ROOT / "Desk.html").write_bytes(review.encode("utf8"))
    print("Desk.html", len(bundle["rows"]), bundle["trace"], bundle["grade"])


if __name__ == "__main__":
    main()
