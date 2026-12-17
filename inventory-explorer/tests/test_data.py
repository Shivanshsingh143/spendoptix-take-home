"""Data rules from the brief.  Run: python3 tests/test_data.py"""
import json, pathlib, itertools
D=json.loads((pathlib.Path(__file__).resolve().parent.parent/"data/inventory.json").read_text(encoding="utf-8")); P=D["properties"]; by={p["id"]:p for p in P}
rows=sorted(n for p in P for n in p["rows"]); assert rows==list(range(2,32)),"every input row used exactly once, numbered as in a spreadsheet"
import csv
raw=list(csv.reader(open(pathlib.Path(__file__).resolve().parent.parent/"data/input.csv",encoding="utf-8")))
for p in P:
    assert {raw[n-1][0] for n in p["rows"]}==set(p["listed"]),p["name"]
assert len({p["name"].lower() for p in P})==len(P)
seen={}
for p in P:
    assert sum(p["languages"].values())==100 and set(p["languages"])<=set(D["languages"])
    for l in p["lines"]:
        assert sum(l["gender"])==sum(l["age"])==sum(l["income"])==100,p["name"]
        assert min(l["gender"]+l["age"]+l["income"])>0,p["name"]
        assert 0<l["floor"]<=l["cpm"] and l["mau"]>0
        assert abs(sum(l["geo"].values())-1)<.001 and abs(sum(l["geo"][m] for m in D["metros"])*100-l["metro"])<.1
        for k in ("gender","age","income"): seen.setdefault((k,tuple(l[k])),[]).append(p["name"])
        full=tuple(l["gender"]+l["age"]+l["income"]); seen.setdefault(("all",full),[]).append(p["name"])
dup={k:v for k,v in seen.items() if len(v)>1}
assert not [k for k in dup if k[0]=="all"],"no two audiences are identical"
for k,v in dup.items(): print("shared",k,v)
for lang in ("Tamil","Telugu"):
    for i in ("jiohotstar","zee5","sunnxt","jiotvplus"): assert lang in by[i]["languages"]
assert by["viki"]["held"] and by["plex"]["held"]
assert {p["id"] for p in P for l in p["lines"] if l["flag"]}=={"samsung","plex","sunnxt"}
print("data tests passed")
