import json, pathlib, urllib.request, datetime, collections
OUT=pathlib.Path("data")
OUT.mkdir(exist_ok=True)
base="https://raw.githubusercontent.com/unitedstates/congress-legislators/gh-pages/"
members={}
# First House meeting for Congresses 1–73, transcribed from
# https://history.house.gov/Institution/Session-Dates/All/
HOUSE_OPENINGS = {i: f"{1789+2*(i-1)}-{md}" for i, md in enumerate("03-04 10-24 12-02 12-07 05-15 12-02 12-07 10-17 12-02 10-26 05-22 11-04 05-24 12-04 12-01 12-06 12-03 12-01 12-05 12-03 12-07 12-05 12-02 12-07 09-04 12-02 05-31 12-04 12-01 12-06 12-03 12-01 12-05 12-03 12-07 12-05 07-04 12-07 12-04 03-04 03-04 03-04 12-01 12-06 10-15 03-18 12-05 12-03 12-07 12-05 12-02 12-07 08-07 12-02 03-15 12-04 12-02 11-09 12-04 12-02 03-15 04-04 04-07 12-06 04-02 05-19 04-11 12-03 12-07 12-05 04-15 12-07 03-09".split(),1)}
MODERN_DELAYED_OPENINGS = {"1971-01-21","1975-01-14","1979-01-15"}
def historical_opening(t):
    s=t["start"]
    year=int(s[:4])
    if year<1789 or year>=1935 or year%2==0 or t["type"]!="rep":
        return False
    return HOUSE_OPENINGS.get((year-1789)//2+1)==s

# Infer delayed opening oaths only for large modern same-chamber cohorts.
# Preserve source service dates and mark inferred constitutional starts.
def normalize(records):
    counts=collections.Counter()
    for m in records:
        for t in m["terms"]:
            s=datetime.date.fromisoformat(t["start"])
            if ((s.year>=1935 and s.year%2 and s.month==1 and 3<s.day<=10) or s.isoformat() in MODERN_DELAYED_OPENINGS or historical_opening(t)) and not t.get("how"):
                counts[(t["type"],t["start"])]+=1
    for m in records:
        for t in m["terms"]:
            s=datetime.date.fromisoformat(t["start"])
            if counts[(t["type"],t["start"])] >= (20 if t["type"]=="rep" else 8) and not t.get("how") and t["end"]>s.replace(month=6,day=1).isoformat():
                # Pre-1873 regular elections could take place after March 4.
                # Do not backdate such members without election evidence.
                if s.year<1873: continue
                # Historical exceptions to the uniform election date persisted.
                if s.year<1935 and t["state"] in ("ME","VT","OR"): continue
                t["legal_start"]=(s.replace(month=3,day=4) if s.year<1935 else s.replace(day=3)).isoformat()
                t["legal_start_inferred"]=True

# Independent Senate historical roster check using official state-by-state lists.
# Dates ending March 3 are inclusive in the Senate table; other end dates are
# treated as transition dates for the atlas, not silently used to rewrite terms.
def senate_reference(records):
    from html.parser import HTMLParser
    import re
    from concurrent.futures import ThreadPoolExecutor
    codes="AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
    class Table(HTMLParser):
        def __init__(self):
            super().__init__();self.rows=[];self.row=None;self.cell=None;self.id=None
        def handle_starttag(self,tag,attrs):
            if tag=="tr":self.row=[];self.id=None
            if tag in ("td","th") and self.row is not None:self.cell=[]
            if tag=="a" and self.row is not None:
                href=dict(attrs).get("href","")
                if "bioguide.congress.gov" in href:
                    m=re.search(r"\b[A-Z]\d{6}\b",href)
                    if m:self.id=m[0]
        def handle_data(self,data):
            if self.cell is not None:self.cell.append(data)
        def handle_endtag(self,tag):
            if tag in ("td","th") and self.cell is not None:
                self.row.append(" ".join(" ".join(self.cell).split()));self.cell=None
            if tag=="tr" and self.row is not None:
                self.rows.append((self.id,self.row));self.row=None
    def date(s):
        m=re.search(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})",s)
        if not m:return None
        months="jan feb mar apr may jun jul aug sep oct nov dec".split()
        try:return datetime.date(int(m[3]),months.index(m[1][:3].lower())+1,int(m[2])).isoformat()
        except ValueError:return None
    def fetch(state):
        url=f"https://www.senate.gov/states/{state}/senators.htm"
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"CongressAtlas/1.0"})
            with urllib.request.urlopen(req,timeout=20) as f:raw=f.read().decode("utf-8","replace")
            p=Table();p.feed(raw);out=[]
            for id,cells in p.rows:
                if not id or len(cells)<4:continue
                start,end=date(cells[2]),date(cells[3])
                if start and (end or "present" in cells[3].lower()):
                    out.append({"id":id,"state":state,"start":start,"end":end,"name":cells[1],"source":url})
            return state,out
        except Exception as e:
            print("Senate reference unavailable",state,e,flush=True);return state,[]
    with ThreadPoolExecutor(max_workers=5) as pool: results=dict(pool.map(fetch,codes))
    terms=collections.defaultdict(list)
    for m in records:
        for t in m["terms"]:
            if t["type"]=="sen":terms[m["id"]["bioguide"],t["state"]].append(t)
    mismatches=[]
    # Every year, midyear, compare official service intervals to existing data.
    for state,rows in results.items():
        for y in range(1789,2027):
            d=f"{y}-07-01"
            if d>datetime.date.today().isoformat():continue
            expected={r["id"] for r in rows if r["start"]<=d and (not r["end"] or d<r["end"])}
            actual={id for (id,s),ts in terms.items() if s==state and any(t.get("legal_start",t["start"])<=d<t["end"] for t in ts)}
            if rows and expected!=actual:mismatches.append({"state":state,"date":d,"missing":sorted(expected-actual),"unexpected":sorted(actual-expected)})
    report={"source":"https://www.senate.gov/states/","states_with_reference":sum(bool(v) for v in results.values()),"failed_states":[s for s,v in results.items() if not v],"mismatches":mismatches}
    (OUT/"senate-reference-audit.json").write_text(json.dumps(report,indent=2))
    (OUT/"senate-reference.json").write_text(json.dumps(results,separators=(",",":")))
    print("Senate reference audit",report["states_with_reference"],"states",len(mismatches),"midyear discrepancies",flush=True)
    return results

records_by_file={}

for filename in ("legislators-historical.json","legislators-current.json"):
    with urllib.request.urlopen(base+filename,timeout=120) as response:
        records=json.load(response)
    print(filename,len(records),flush=True)
    if len(records)<(10000 if "historical" in filename else 400):
        raise RuntimeError("Unexpectedly incomplete source: "+filename)
    records_by_file[filename]=records
normalize([m for records in records_by_file.values() for m in records])
# Congressional Record, January 9, 2025: resignation effective January 10.
for records in records_by_file.values():
    for m in records:
        if m["id"]["bioguide"]=="V000137":
            for t in m["terms"]:
                if t["type"]=="sen" and t["state"]=="OH" and t["start"]<"2025-01-10"<t["end"]:
                    t["source_end"]=t["end"]
                    t["end"]="2025-01-10"
                    t["end_source"]="https://www.govinfo.gov/content/pkg/CREC-2025-01-09/pdf/CREC-2025-01-09-pt1-PgS69-6.pdf"
assert not any(t["type"]=="sen" and t["start"]<="2025-01-10"<t["end"] for records in records_by_file.values() for m in records if m["id"]["bioguide"]=="V000137" for t in m["terms"])

senate_reference([m for records in records_by_file.values() for m in records])
for filename,records in records_by_file.items():
    (OUT/filename).write_text(json.dumps(records,separators=(",",":")))
    for m in records:
        for t in m["terms"]:
            key=(m["id"]["bioguide"],t["type"],t["state"],t.get("district"),t["start"],t["end"])
            members[key]=t
def start(c):
    return datetime.date(1789+2*(c-1),3,4) if c<74 else datetime.date(1935+2*(c-74),1,3)
rows=[]
for c in range(1,120):
    days=[start(c),start(c)+datetime.timedelta(days=120),start(c)+datetime.timedelta(days=365),datetime.date.fromisoformat(HOUSE_OPENINGS[c]) if c in HOUSE_OPENINGS else datetime.date.fromisoformat({92:"1971-01-21",94:"1975-01-14",96:"1979-01-15"}[c]) if c in (92,94,96) else start(c)+datetime.timedelta(days=14)]
    row={"congress":c}
    for i,d in enumerate(days):
        counts=collections.Counter(t["type"] for t in members.values() if t.get("legal_start",t["start"])<=d.isoformat()<t["end"])
        row[["opening","day120","day365","first_meeting"][i]]={"date":d.isoformat(),"house":counts["rep"],"senate":counts["sen"]}
    rows.append(row)
    print(c,row["opening"],row["day120"],row["day365"],row["first_meeting"],flush=True)
suspect=[r for r in rows if r["day120"]["house"]<30 or r["day120"]["senate"]<10 or r["opening"]["house"]<r["day120"]["house"]*.5]
report={"congresses":rows,"suspect":suspect,"unique_terms":len(members),"historical_house_openings":HOUSE_OPENINGS}
(OUT/"membership-audit.json").write_text(json.dumps(report,indent=2))
print("SUSPECT CONGRESSES",json.dumps(suspect),flush=True)
if any(r["day120"]["house"]<30 or r["day120"]["senate"]<10 for r in rows):
    print("WARNING: incomplete midterm membership coverage; inspect audit output",flush=True)
