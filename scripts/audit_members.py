import json, pathlib, urllib.request, datetime, collections
OUT=pathlib.Path("data")
OUT.mkdir(exist_ok=True)
base="https://raw.githubusercontent.com/unitedstates/congress-legislators/gh-pages/"
members={}
for filename in ("legislators-historical.json","legislators-current.json"):
    with urllib.request.urlopen(base+filename,timeout=120) as response:
        records=json.load(response)
    print(filename,len(records),flush=True)
    if len(records)<(10000 if "historical" in filename else 400):
        raise RuntimeError("Unexpectedly incomplete source: "+filename)
    (OUT/filename).write_text(json.dumps(records,separators=(",",":")))
    for m in records:
        for t in m["terms"]:
            key=(m["id"]["bioguide"],t["type"],t["state"],t.get("district"),t["start"],t["end"])
            members[key]=t
def start(c):
    return datetime.date(1789+2*(c-1),3,4) if c<74 else datetime.date(1935+2*(c-74),1,3)
rows=[]
for c in range(1,120):
    days=[start(c),start(c)+datetime.timedelta(days=120),start(c)+datetime.timedelta(days=365)]
    row={"congress":c}
    for i,d in enumerate(days):
        counts=collections.Counter(t["type"] for t in members.values() if t["start"]<=d.isoformat()<t["end"])
        row[["opening","day120","day365"][i]]={"date":d.isoformat(),"house":counts["rep"],"senate":counts["sen"]}
    rows.append(row)
    print(c,row["opening"],row["day120"],row["day365"],flush=True)
suspect=[r for r in rows if r["day120"]["house"]<30 or r["day120"]["senate"]<10 or r["opening"]["house"]<r["day120"]["house"]*.5]
report={"congresses":rows,"suspect":suspect,"unique_terms":len(members)}
(OUT/"membership-audit.json").write_text(json.dumps(report,indent=2))
print("SUSPECT CONGRESSES",json.dumps(suspect),flush=True)
if any(r["day120"]["house"]<30 or r["day120"]["senate"]<10 for r in rows):
    print("WARNING: incomplete midterm membership coverage; inspect audit output",flush=True)
