"""Score a locked set of fictional turns, never live visitor text."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = "4636be42aa74951646f74297f1c93eb59be10e00ce0a1bd290e9f7b2898b1ffa"
VERSIONS = ("before", "after")


def read(name):
    return json.loads((ROOT / "evidence" / name).read_text(encoding="utf8"))


def verify():
    def sha(name):
        return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    if sha("evidence/lock3.json") != LOCK:
        raise RuntimeError("Wrong lock file")
    for name, expected in read("lock3.json").items():
        if sha(name) != expected:
            raise RuntimeError("Changed fixture or classifier: " + name)


def inputs():
    verify()
    blind = [dict(id=p["id"]+"-"+lang, lang=lang, question=p[lang], expected=p["label"])
             for p in read("blind.json") for lang in ("en", "ko")]
    dev = [dict(id=r["id"], question=r["question"], lang=r["lang"],
                expected="unknown" if r["expected"] == "hold" else r["expected"])
           for r in read("paired.json")]
    for rows, pairs in [(blind,48),(dev,32)]:
        ids = {r['id'] for r in rows}
        paired = {(r["id"].rsplit("-",1)[0], r["expected"]) for r in rows}
        if (len(rows)!=pairs*2 or len(ids)!=len(rows) or len(paired)!=pairs or
                any(i+"-"+l not in ids for i,_ in paired for l in ("en","ko"))):
            raise ValueError("Incomplete paired fixture")
    return {"blind": blind, "development": dev}


def walk(key):
    from audit_lane import case
    for rows in inputs().values():
        for r in rows:
            if r["id"] == key:
                return case(r,trace=True)
    raise ValueError("No such case")


def totals(scores, version):
    counts = Counter(dict(n=len(scores), pairs=len(scores)//2))
    good = Counter()
    for row in scores:
        v, target = row[version], row["expected"]
        counts["unsupported"] += target == "unknown"
        counts["intent"] += v["intent"]
        counts["complete"] += v["complete"]
        counts["en" if row["lang"]=="en" else "ko"] += v["intent"]
        counts["wrongPass"] += v["own"] is True and not v["intent"]
        counts["lookup"] += v["lookups"]
        if v["intent"]:
            good[row["id"].rsplit("-",1)[0]] += 1
        elif target == "unknown":
            counts["overreach"] += 1
        elif v["field"] == "unknown":
            counts["abstain"] += 1
        else:
            counts["other"] += 1
    counts["both"] = sum(n == 2 for n in good.values())
    assert counts["n"] == sum(counts[k] for k in ("intent","overreach","abstain","other"))
    return {k:counts[k] for k in ("n","pairs","unsupported","intent","both","en","ko",
                                  "overreach","abstain","other","wrongPass","lookup","complete")}


def compare():
    from audit_lane import case
    sets = {}
    for name, rows in inputs().items():
        scores = [case(row) for row in rows]
        summary = {v: totals(scores,v) for v in VERSIONS}
        summary["improved"] = sum(r["after"]["intent"] and not r["before"]["intent"] for r in scores)
        summary["regressed"] = sum(r["before"]["intent"] and not r["after"]["intent"] for r in scores)
        sets[name] = dict(summary=summary, rows=scores)
    return sets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true", help="Refresh local evidence files")
    args = parser.parse_args()
    runs = compare()
    for name,s in runs.items():
        print(name, s["summary"])
        for r in s["rows"]:
            if not r["after"]["intent"]:
                print(r["id"],r["expected"],"→",r["after"]["field"],r["question"])
    if args.save:
        for filename,data in (("study",runs), ("walk",walk("P17-en"))):
            (ROOT / "evidence" / (filename + ".json")).write_bytes(
                (json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode("utf8"))
