"""Build an independent, conservative education index from bulk Bioguide biographies."""
import csv, io, json, pathlib, re, urllib.request, zipfile, unicodedata
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"data"/"education"
OUT.mkdir(parents=True,exist_ok=True)
URL="https://raw.githubusercontent.com/declanrjb/congress-bioguide/main/congressional-bioguide.zip"
aliases={
"college of new jersey":"Princeton University",
"west texas state university":"West Texas A&M University",
"university of the state of new york at buffalo":"University at Buffalo",
"united states military academy at west point":"United States Military Academy",
"u.s. military academy":"United States Military Academy",
"u.s. naval academy":"United States Naval Academy",
}
DEG=r"(?:A\.?\s*[ABDS]\.?|B\.?\s*(?:A|S|L|Ed|C|Ph|B\.?A)\.?|M\.?\s*(?:A|S|D|B\.?A|Ed|P\.?A)\.?|LL\.?\s*[BDM]\.?|J\.?\s*D\.?|Ph\.?\s*D\.?|D\.?\s*D\.?\s*S\.?|Sc\.?\s*D\.?|D\.?\s*O\.?)"
SCHOOL=r"\b(?:university|college|school|academy|institute|seminary|conservatory|polytechnic)\b"
def norm(s):
    return re.sub(r"\s+"," ",unicodedata.normalize("NFKC",s)).strip(" ,.;").casefold()
def canonical(s):
    s=re.sub(r"^(?:the\s+)", "",s.strip(" ,.;"),flags=re.I)
    return aliases.get(norm(s),s)
def named(s):
    return bool(re.search(SCHOOL,s,re.I) and re.search(r"[A-Z][a-z]",s) and not re.fullmatch(r"(?:public|private|common|district|local|country|rural|high|grammar|elementary|secondary|preparatory|law|medical|business|normal) schools?",s,re.I))
def parse(bio):
    result=[]
    seen=set()
    for clause in re.split(r";|\n",bio):
        clause=clause.strip()
        if not clause: continue
        degree=re.match(r"^("+DEG+r")\s*,\s*([^,;]+)(?:,\s*([^;]+))?",clause,re.I)
        action=re.search(r"\b(graduated from|was graduated from|graduated at|attended|studied at|enrolled at|received (?:a |an )?(?:degree|doctorate) from)\s+(?:the\s+)?(.+)",clause,re.I)
        faculty=re.search(r"\b(?:professor|lecturer|instructor|faculty member|teacher)\b.{0,70}?\b(?:at|of)\s+(.+)",clause,re.I)
        rec=None
        if degree:
            school=degree[2].strip()
            rec={"relation":"degree","degree":degree[1],"school":school}
        elif action:
            school=re.split(r",|\s+in\s+\d{4}|\s+from\s+\d{4}|\s+and\s+(?:was|became|graduated|studied|attended|received)\b",action[2],1)[0]
            rec={"relation":"graduated" if "graduated" in action[1].lower() or "received" in action[1].lower() else "attendance","school":school}
        elif faculty:
            school=re.split(r",|\s+in\s+\d{4}|\s+from\s+\d{4}",faculty[1],1)[0]
            rec={"relation":"faculty","school":school}
        if rec is None or not named(rec["school"]): continue
        if re.search(r"honorary|honoris causa",clause,re.I): rec["relation"]="honorary"
        school=rec["school"].strip(" ,.;")
        rec["school"]=school
        rec["institution"]=canonical(school)
        rec["evidence"]=clause
        years=re.findall(r"\b(?:17|18|19|20)\d{2}\b",clause)
        if len(years)==1: rec["year"]=int(years[0])
        elif len(years)>1 and re.search(r"\b"+years[0]+r"\s*[-–]\s*(?:19|20|18|17)?\d{2,4}",clause):
            rec["start_year"]=int(years[0])
        key=(norm(rec["institution"]),rec["relation"],rec.get("degree"),rec.get("year"),rec.get("start_year"))
        if key not in seen: result.append(rec);seen.add(key)
    return result
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"CongressAtlas/1.0"})
    with urllib.request.urlopen(req,timeout=90) as r: blob=r.read()
    z=zipfile.ZipFile(io.BytesIO(blob))
    candidates=[n for n in z.namelist() if n.lower().endswith(".csv") and "directory" in n.lower()]
    if not candidates: raise RuntimeError("Biography CSV not found: "+str(z.namelist()))
    records={}
    count=Counter()
    institutions={}
    for row in csv.DictReader(io.TextIOWrapper(z.open(candidates[0]),encoding="utf-8-sig")):
        id=row.get("usCongressBioId")
        bio=row.get("profileText") or ""
        if not id: continue
        education=parse(bio)
        records[id]=education
        count["biographies"]+=1
        if education: count["members_with_named_education"]+=1
        elif re.search(r"\b(?:school|college|university|educated|education|studied|graduated|academy)\b",bio,re.I): count["unresolved_education_mentions"]+=1
        for e in education:
            key=norm(e["institution"])
            i=institutions.setdefault(key,{"name":e["institution"],"aliases":set(),"count":0})
            i["aliases"].add(e["school"]);i["count"]+=1
    if len(records)<10000: raise RuntimeError(f"Incomplete biography source: {len(records)}")
    for i in institutions.values(): i["aliases"]=sorted(i["aliases"])
    for name,obj in [("members",records),("institutions",institutions),("audit",{**count,"institutions":len(institutions),"source":URL,"method":"Conservative rule-based extraction; incomplete and not independently validated"})]:
        (OUT/f"{name}.json").write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
    print(dict(count),"institutions",len(institutions),flush=True)
if __name__=="__main__": main()
