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
# Parent names are explicit where the school name does not identify its university.
PARENTS={
"harvard college":"Harvard University","harvard law school":"Harvard University","harvard business school":"Harvard University","harvard medical school":"Harvard University",
"yale college":"Yale University","yale law school":"Yale University","yale divinity school":"Yale University",
"columbia college in new york":"Columbia University","columbia law school":"Columbia University",
"cornell law school":"Cornell University","cornell university law school":"Cornell University",
"wharton school":"University of Pennsylvania","wharton school of finance and commerce":"University of Pennsylvania","wharton school of business":"University of Pennsylvania",
"georgetown law center":"Georgetown University","georgetown university law center":"Georgetown University",
"stanford law school":"Stanford University","duke law school":"Duke University",
"university of texas":"University of Texas at Austin","university of california at berkeley":"University of California, Berkeley",
"university of california at los angeles":"University of California, Los Angeles",
"college of william and mary":"William & Mary","college of william & mary":"William & Mary",
"massachusetts institute of technology":"Massachusetts Institute of Technology",
}
# Explicit modern affiliation cohorts, not historical conference membership.
CONFERENCES={
"Ivy League":["Brown University","Columbia University","Cornell University","Dartmouth College","Harvard University","University of Pennsylvania","Princeton University","Yale University"],
"SEC":["University of Alabama","Auburn University","University of Arkansas","University of Florida","University of Georgia","University of Kentucky","Louisiana State University","University of Mississippi","Mississippi State University","University of Missouri","University of Oklahoma","University of South Carolina","University of Tennessee","University of Texas at Austin","Texas A&M University","Vanderbilt University"],
"Big Ten":["University of Illinois","Indiana University","University of Iowa","University of Maryland","University of Michigan","Michigan State University","University of Minnesota","University of Nebraska","Northwestern University","Ohio State University","University of Oregon","Pennsylvania State University","Purdue University","Rutgers University","University of California, Los Angeles","University of Southern California","University of Washington","University of Wisconsin"],
"ACC":["Boston College","University of California, Berkeley","Clemson University","Duke University","Florida State University","Georgia Institute of Technology","University of Louisville","University of Miami","University of North Carolina","North Carolina State University","University of Notre Dame","University of Pittsburgh","Southern Methodist University","Stanford University","Syracuse University","University of Virginia","Virginia Tech","Wake Forest University"],
"Big 12":["University of Arizona","Arizona State University","Baylor University","Brigham Young University","University of Central Florida","University of Cincinnati","University of Colorado","University of Houston","Iowa State University","University of Kansas","Kansas State University","Oklahoma State University","Texas Christian University","Texas Tech University","University of Utah","West Virginia University"],
"Patriot League":["American University","United States Military Academy","Boston University","Bucknell University","Colgate University","College of the Holy Cross","Lafayette College","Lehigh University","Loyola University Maryland","United States Naval Academy"],
}
def parent(s):
    k=norm(s)
    if k in PARENTS:return PARENTS[k]
    # Only consolidate explicit university names, never a free-standing law college.
    m=re.match(r"^(.+?\bUniversity(?: of [A-Z][\w .&'-]+?)?)\s+(?:law|medical|business|graduate|dental|engineering|school of|college of|department of|faculty of)\b.*$",s,re.I)
    if m:return canonical(m.group(1))
    m=re.match(r"^(?:school|college|department|faculty) of .+? (?:at|of) (.+\bUniversity\b.*)$",s,re.I)
    if m:return canonical(m.group(1))
    return canonical(s)
def level(e):
    s=e["school"].lower()
    d=re.sub(r"[^a-z]","",e.get("degree","").lower())
    if re.search(r"high school|secondary school|grammar school|preparatory school",s):return "secondary"
    if d in ("jd","llb","llm","lld") or re.search(r"law school|school of law|college of law|law center",s):return "law"
    if d in ("md","do","dds","dmd") or re.search(r"medical school|school of medicine|college of medicine|dental school",s):return "medicine"
    if d.startswith("b") or d in ("aa","as","ad","ab"):return "undergraduate"
    if d.startswith("m") or d in ("phd","scd") or re.search(r"graduate school|business school|divinity school",s):return "graduate"
    return "unspecified"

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
        rec["institution"]=parent(canonical(school))
        rec["level"]=level(rec)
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
            i.setdefault("levels",set()).add(e["level"])
    if len(records)<10000: raise RuntimeError(f"Incomplete biography source: {len(records)}")
    for i in institutions.values():
        i["aliases"]=sorted(i["aliases"])
        i["levels"]=sorted(i["levels"])
        i["conferences"]=[name for name,schools in CONFERENCES.items() if norm(i["name"]) in {norm(s) for s in schools}]
    for name,obj in [("members",records),("institutions",institutions),("audit",{**count,"institutions":len(institutions),"source":URL,"method":"Conservative rule-based extraction; incomplete and not independently validated"})]:
        (OUT/f"{name}.json").write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
    print(dict(count),"institutions",len(institutions),flush=True)
if __name__=="__main__": main()
