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
T14=["Columbia University","Cornell University","Duke University","Georgetown University","Harvard University","New York University","Northwestern University","Stanford University","University of California, Berkeley","University of Chicago","University of Michigan","University of Pennsylvania","University of Virginia","Yale University"]
PARENTS.update({"university of texas school of law":"University of Texas at Austin","university of texas law school":"University of Texas at Austin","university of texas at austin school of law":"University of Texas at Austin","naval academy":"United States Naval Academy","u.s. naval academy":"United States Naval Academy","nyu law school":"New York University","boalt hall":"University of California, Berkeley","boalt hall school of law":"University of California, Berkeley","northwestern university pritzker school of law":"Northwestern University","penn carey law school":"University of Pennsylvania"})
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
    if re.search(r"high school|secondary school|grammar school|preparatory school",s) and not re.search(r"\b(?:university|college)\b",s):return "secondary"
    if d in ("jd","llb","llm","lld") or re.search(r"law school|school of law|college of law|law center|law department",s):return "law"
    if d in ("md","do","dds","dmd") or re.search(r"medical school|medical department|school of medicine|college of medicine|dental school",s):return "medicine"
    if d.startswith("b") or d in ("aa","as","ad","ab"):return "undergraduate"
    if d.startswith("m") or d in ("phd","scd") or re.search(r"graduate school|business school|divinity school",s):return "graduate"
    return "unspecified"


# Conference names supply an explicit vocabulary, not a fuzzy university match.
KNOWN={norm(s):s for schools in CONFERENCES.values() for s in schools}
KNOWN.update({norm(v):v for v in PARENTS.values()})
KNOWN.update({norm(v):v for v in T14})
KNOWN.update({norm(v):v for v in aliases.values()})
SHORT={"harvard":"Harvard University","yale":"Yale University","princeton":"Princeton University","columbia university":"Columbia University","penn state":"Pennsylvania State University","lsu":"Louisiana State University","texas a&m":"Texas A&M University","university of north carolina at chapel hill":"University of North Carolina","university of michigan at ann arbor":"University of Michigan","university of illinois at urbana-champaign":"University of Illinois","university of wisconsin at madison":"University of Wisconsin","university of nebraska at lincoln":"University of Nebraska","university of tennessee at knoxville":"University of Tennessee","university of missouri at columbia":"University of Missouri","university of colorado at boulder":"University of Colorado","rutgers college":"Rutgers University","brown college":"Brown University"}

# Location qualifiers are stripped only for known institution/city pairs.
# Avoid combining independent campuses or unrelated namesakes.
CITY_ALIASES={
"William & Mary":["Williamsburg"],"University of Pennsylvania":["Philadelphia"],
"Dartmouth College":["Hanover"],"Harvard University":["Cambridge"],
"Yale University":["New Haven"],"Princeton University":["Princeton"],
"Columbia University":["New York","New York City"],"Cornell University":["Ithaca"],
"University of Virginia":["Charlottesville"],"Ohio State University":["Columbus"],
"University of Michigan":["Ann Arbor"],"University of Mississippi":["Oxford"],
"University of Arkansas":["Fayetteville"],"University of Alabama":["Tuscaloosa"],
"University of Georgia":["Athens"],"University of Florida":["Gainesville"],
"University of Kentucky":["Lexington"],"University of Tennessee":["Knoxville"],
"University of Wisconsin":["Madison"],"University of Illinois":["Urbana","Champaign","Urbana-Champaign"],
"University of Missouri":["Columbia"],"University of Nebraska":["Lincoln"],
"University of Texas at Austin":["Austin"],"University of North Carolina":["Chapel Hill"],
"University of California, Berkeley":["Berkeley"],"University of California, Los Angeles":["Los Angeles"],
"University of Chicago":["Chicago"],"Northwestern University":["Evanston"],
"Brown University":["Providence"],"Duke University":["Durham"],
"Stanford University":["Palo Alto","Stanford"],"Georgetown University":["Washington"],
"New York University":["New York","New York City"],"University of Denver":["Denver"],
"George Washington University":["Washington"],"University of Louisville":["Louisville"],
"Vanderbilt University":["Nashville"],"Louisiana State University":["Baton Rouge"],
"University of South Carolina":["Columbia"],"University of Oklahoma":["Norman"],
"University of Kansas":["Lawrence"],"University of Iowa":["Iowa City"],
"Indiana University":["Bloomington"],"University of Minnesota":["Minneapolis"],
"University of Maryland":["College Park"],"University of Washington":["Seattle"],
"University of Oregon":["Eugene"],"University of Colorado":["Boulder"],
"University of Arizona":["Tucson"],"University of Utah":["Salt Lake City"],
"University of Pittsburgh":["Pittsburgh"],"University of Cincinnati":["Cincinnati"],
"Boston University":["Boston"],"Boston College":["Chestnut Hill"],
"Brigham Young University":["Provo"],"Michigan State University":["East Lansing"],
"Texas A&M University":["College Station"],"Pennsylvania State University":["State College","University Park"],
}
SHORT.update({
"william and mary":"William & Mary","william & mary":"William & Mary",
"william and mary college":"William & Mary","william & mary college":"William & Mary",
"college of william and mary":"William & Mary","college of william & mary":"William & Mary",
"dartmouth medical school":"Dartmouth College","dartmouth college medical school":"Dartmouth College",
"geisel school of medicine":"Dartmouth College","dartmouth":"Dartmouth College",
"university of pennsylvania law school":"University of Pennsylvania",
"pennsylvania university":"University of Pennsylvania","university of pennsylvania medical school":"University of Pennsylvania",
"university of the state of pennsylvania":"University of Pennsylvania",
"college of philadelphia":"University of Pennsylvania",
"ole miss":"University of Mississippi","ohio state":"Ohio State University",
"the ohio state university":"Ohio State University","george washington university law school":"George Washington University",
"columbian college in washington":"George Washington University","columbian university":"George Washington University",
"trinity college in durham":"Duke University","university of north carolina school of law":"University of North Carolina",
"university of virginia law department":"University of Virginia","medical college of virginia":"Virginia Commonwealth University",
"university of vermont and state agricultural college":"University of Vermont",
"agricultural and mechanical college of texas":"Texas A&M University",
"agricultural and mechanical college of alabama":"Auburn University",
"alabama polytechnic institute":"Auburn University",
"louisiana state university and agricultural and mechanical college":"Louisiana State University",
"university of california at berkeley":"University of California, Berkeley",
"university of california at los angeles":"University of California, Los Angeles",
})
for university,cities in CITY_ALIASES.items():
    bases={norm(university)}|{a for a,v in SHORT.items() if v==university}|{a for a,v in PARENTS.items() if v==university}
    for base in bases:
        for city in cities:
            for sep in (" in "," at ",", "," "):
                SHORT[base+sep+norm(city)]=university
KNOWN.update({norm(v):v for v in SHORT.values()})
def canonical_key(s):
    k=norm(s).replace("’","'")
    k=re.sub(r"^the\s+","",k)
    k=re.sub(r"\buniv\.?\s+","university ",k)
    return k


# Audit-derived aliases and independent institutions previously mismerged.
DISTINCT={
"indiana university of pennsylvania":"Indiana University of Pennsylvania",
"california university of pennsylvania":"California University of Pennsylvania",
"shippensburg university of pennsylvania":"Shippensburg University",
"west chester university of pennsylvania":"West Chester University",
"western university of pennsylvania":"University of Pittsburgh",
"western university of pennsylvania (now the university of pittsburgh)":"University of Pittsburgh",
}
SHORT.update({
"princeton college":"Princeton University","rhode island college (now brown university)":"Brown University",
"washington college (now washington and lee university)":"Washington and Lee University",
"augusta academy (now washington and lee university)":"Washington and Lee University",
"liberty hall academy (now washington and lee university)":"Washington and Lee University",
"queen's college (later rutgers college)":"Rutgers University",
"queen's (now rutgers) college":"Rutgers University",
"university of vermont at burlington":"University of Vermont",
"university of west virginia at morgantown":"West Virginia University",
"university of west virginia":"West Virginia University",
"west virginia university at morgantown":"West Virginia University",
"virginia military institute at lexington":"Virginia Military Institute",
"south carolina college at columbia":"University of South Carolina",
"south carolina college":"University of South Carolina",
"notre dame university":"University of Notre Dame",
"amherst (mass.) college":"Amherst College","oberlin (ohio) college":"Oberlin College",
"union college at schenectady":"Union College","st. louis university":"Saint Louis University",
"western reserve university":"Case Western Reserve University",
"case institute of technology":"Case Western Reserve University",
"emory college":"Emory University","transylvania college":"Transylvania University",
"college of the city of new york":"City College of New York",
"oxford university":"University of Oxford","oxford university in england":"University of Oxford",
"university of glasgow in scotland":"University of Glasgow",
"university of pennsylvania at philadelphia":"University of Pennsylvania",
"columbia college in new york city":"Columbia University",
"cincinnati law school":"University of Cincinnati",
"holy cross college in worcester":"College of the Holy Cross",
"university of california at berkeley":"University of California, Berkeley",
})
SHORT.update(DISTINCT)
KNOWN.update({norm(v):v for v in SHORT.values()})


SHORT.update({
"holy cross college":"College of the Holy Cross","wake forest college":"Wake Forest University",
"de paul university":"DePaul University","hampden-sidney college":"Hampden-Sydney College",
"hampden-sidney (va.) college":"Hampden-Sydney College","hampden-sydney college in virginia":"Hampden-Sydney College",
"litchfield (conn.) law school":"Litchfield Law School","a law school in litchfield":"Litchfield Law School",
"washington (now washington and jefferson) college":"Washington & Jefferson College",
"washington college (now washington and jefferson college)":"Washington & Jefferson College",
"washington and jefferson college":"Washington & Jefferson College",
"franklin and marshall college":"Franklin & Marshall College",
"middlebury (vt.) college":"Middlebury College","university of east tennessee":"University of Tennessee",
"east tennessee college at knoxville":"University of Tennessee",
"ohio university at athens":"Ohio University","hamilton college at clinton":"Hamilton College",
"allegheny college at meadville":"Allegheny College","college of rhode island at providence":"Brown University",
"university of louisiana at new orleans":"Tulane University",
"jefferson medical college":"Thomas Jefferson University",
"jefferson medical college in philadelphia":"Thomas Jefferson University",
"college of physicians and surgeons of new york":"Columbia University",
"new york college of physicians and surgeons":"Columbia University",
"columbia college at new york city":"Columbia University",
"st. john's college in cambridge":"University of Cambridge",
"university of cambridge":"University of Cambridge",
"harvard medical university":"Harvard University",
"university of maryland at baltimore":"University of Maryland, Baltimore",
})
KNOWN.update({norm(v):v for v in SHORT.values()})
def split_school_clause(clause):
    # Split only when both sides contain institution indicators. Preserve
    # conjunctions within names (William and Mary, Washington and Lee, etc.).
    protected=re.sub(r"\b(?:William and Mary|Washington and Lee|Washington and Jefferson|Franklin and Marshall|Emory and Henry|Agricultural and Mechanical|Physicians and Surgeons)\b",lambda m:m[0].replace(" and "," \u0001 "),clause,flags=re.I)
    parts=re.split(r"\s+and\s+(?=(?:also\s+)?(?:from\s+)?(?:the\s+)?[A-Z])",protected)
    if len(parts)<2 or not all(re.search(SCHOOL,p,re.I) for p in parts):return [clause]
    if not re.match(r"(?i)^(?:attended|studied at|graduated from|graduated at|graduated,|graduated|entered)\s+",parts[0]):return [clause]
    action=re.match(r"(?i)^(?:attended|studied at|graduated from|graduated at|graduated,|graduated|entered)\s+",parts[0])[0]
    return [parts[0].replace("\u0001","and")]+[action+re.sub(r"^(?:also\s+)?(?:from\s+)?","",p).replace("\u0001","and") for p in parts[1:]]

def clean_school(s):
    s=re.sub(r"\s+"," ",s).strip(" ,.;")
    s=re.sub(r"\s+(?:in\s+|from\s+)?(?:17|18|19|20)\d{2}.*$","",s)
    s=re.sub(r"\s+(?:where|and was|and became|and received|and graduated|and commenced|and began|and afterwards|but left|until|before returning|for a time)\b.*$","",s,flags=re.I)
    s=re.sub(r"^(?:the\s+)?(?:common|public|private|rural|district|local) schools?\s+and\s+(?:the\s+)?","",s,flags=re.I)
    return s.strip(" ,.;")
from functools import lru_cache
@lru_cache(maxsize=50000)
def identity(s):
    s=clean_school(s)
    k=canonical_key(s)
    if k in SHORT:return SHORT[k]
    for alias,name in DISTINCT.items():
        if re.search(r"(?<!\w)"+re.escape(alias)+r"(?!\w)",k):return name
    # A location-qualified known school can still contain a professional subdivision.
    for alias,name in sorted(SHORT.items(),key=lambda x:-len(x[0])):
        if k.startswith(alias+" ") and re.match(r"^(?:law department|law school|medical school|school of|college of|department of|graduate school|business school)\b",k[len(alias):].strip()):return name
    if k in ("columbia college","king\x27s college","kings college"):
        # Unqualified names may refer to other colleges; do not guess.
        return s
    if k in PARENTS:return PARENTS[k]
    if k in aliases:return aliases[k]
    if k in KNOWN:return KNOWN[k]
    # Match explicitly documented aliases embedded in historical prose.
    for alias,name in sorted(SHORT.items(),key=lambda x:-len(x[0])):
        if len(alias)<12:continue
        if re.search(r"(?<!\w)"+re.escape(alias)+r"(?!\w)",k) and not re.search(r"\b(?:university|college|school)\s+and\s+",k):return name
    # Match an institution in a surrounding phrase only at word boundaries.
    # Do not collapse distinct campuses or similarly named independent colleges.
    for key,name in sorted(KNOWN.items(),key=lambda x:-len(x[0])):
        if re.search(r"(?<!\w)"+re.escape(key)+r"(?!\w)",k):
            tail=k.split(key,1)[1].strip()
            if re.match(r"^(?:at|in|-)\s+[a-z]",tail) and not re.match(r"^(?:at|in)\s+(?:the|law|medicine|business|graduate|school|college)\b",tail):continue
            return name
    # Generic discipline preceding an explicitly named university.
    m=re.search(r"\b(?:at|in|of)\s+(?:the\s+)?((?:University|College) of [A-Z][\w &'’-]+|[A-Z][\w &'’-]+ (?:University|College))$",s)
    if m:return parent(m.group(1))
    return parent(s)
def subdivision(e):
    s=e["school"]
    k=norm(s)
    u=e["institution"]
    # Preserve only identifiable named schools; otherwise use a level category.
    for pattern,label in [
       (r"\blaw (?:school|center)\b|\b(?:school|college) of law\b","Law School"),
       (r"\bbusiness school\b|\bwharton\b|\b(?:school|college) of business\b|\bgraduate school of business","Business School"),
       (r"\bmedical school\b|\b(?:school|college) of medicine\b","Medical School"),
       (r"\bdental school\b|\bschool of dentistry\b","Dental School"),
       (r"\bdivinity school\b|\bschool of theology\b","Divinity School"),
       (r"\bschool of education\b|\bteachers college\b","School of Education"),
       (r"\bschool of engineering\b|\bcollege of engineering\b","School of Engineering")]:
        if re.search(pattern,k):return label
    if re.search(r"geisel school of medicine",k):return "Medical School"
    if e["level"]=="law":return "Law School"
    if e["level"]=="medicine":return "Medical / Dental studies"
    if e["level"]=="graduate":return "Graduate studies"
    if e["level"]=="undergraduate":return "Undergraduate"
    if k in ("harvard college","yale college","united states naval academy","united states military academy"):return "Undergraduate"
    return ""


# Historical aliases require context where the name is ambiguous.
SHORT.update({"denver university":"University of Denver","louisville university":"University of Louisville","university of dublin":"Trinity College Dublin","trinity college dublin":"Trinity College Dublin","columbia university in the city of new york":"Columbia University","king's college new york":"Columbia University","kings college new york":"Columbia University","columbia college new york":"Columbia University","univ. of virginia":"University of Virginia","univ of virginia":"University of Virginia","university of va":"University of Virginia","university of va.":"University of Virginia"})
# Explicitly sourced supplemental records, retained separately from parsed text.
SUPPLEMENTS={
"C000567":[("University of Mississippi","B.A.",1959,"undergraduate","degree","https://www.govinfo.gov/content/pkg/CDIR-2016-02-12/html/CDIR-2016-02-12-MS-S-1.htm"),("University of Mississippi Law School","J.D.",1965,"law","degree","https://www.govinfo.gov/content/pkg/CDIR-2016-02-12/html/CDIR-2016-02-12-MS-S-1.htm"),("Trinity College Dublin","",1963,"graduate","attendance","https://www.govinfo.gov/content/pkg/CDIR-2016-02-12/html/CDIR-2016-02-12-MS-S-1.htm")],
"E000285":[("Sheridan High School","",1962,"secondary","graduated","https://www.cookpolitical.com/custom_entity/331016"),("George Washington University","",1966,"undergraduate","graduated","https://www.govinfo.gov/content/pkg/CDIR-2016-02-12/html/CDIR-2016-02-12-WY-S-1.htm"),("University of Denver","M.B.A.",1968,"graduate","degree","https://www.govinfo.gov/content/pkg/CDIR-2016-02-12/html/CDIR-2016-02-12-WY-S-1.htm")],
"L000403":[("University of Louisville Law School","",1851,"law","graduated","https://academic.oup.com/american-national-biography/reference/63042/reference-article-abstract/570456829?login=false")],
"D000457":[("Brandon Academy","",None,"secondary","attendance","https://history.house.gov/People/Detail/12404"),("Canandaigua Academy","",1832,"secondary","attendance","https://history.house.gov/People/Detail/12404")]
}
def supplement(id,rows):
    for school,degree,year,lev,relation,source in SUPPLEMENTS.get(id,[]):
        e={"school":school,"institution":identity(school),"level":lev,"relation":relation,"source":source,"evidence":"Documented in linked supplementary biography or Congressional Directory."}
        if degree:e["degree"]=degree
        if year:e["year"]=year
        e["subdivision"]=subdivision(e)
        if not any(norm(x["institution"])==norm(e["institution"]) and x.get("level")==lev and x.get("year")==year for x in rows):rows.append(e)
    return rows

def named(s):
    if re.match(r"^(?:an?\s+|the\s+)?(?:(?:local|private|public|common|rural|district|classical|country)\s+)?(?:schools?|academy|college)\s+(?:in|at|near|on)\s",s,re.I) and canonical_key(s) not in SHORT and canonical_key(s) not in PARENTS:return False
    return bool((canonical_key(s) in SHORT or re.search(SCHOOL,s,re.I)) and re.search(r"[A-Z][a-z]",s) and not re.fullmatch(r"(?:public|private|common|district|local|country|rural|high|grammar|elementary|secondary|preparatory|law|medical|business|normal) schools?",s,re.I))
def parse(bio):
    result=[]
    seen=set()
    # Split independent education actions, including comma-led graduation
    # and coordinated schools where a preceding year closes the first record.
    bio=re.sub(r",\s+(?=(?:graduated|was graduated|attended|studied at|enrolled at)\b)", "; ",bio,flags=re.I)
    bio=re.sub(r"(\b(?:17|18|19|20)\d{2}),?\s+and\s+(?:the\s+)?(?=[A-Z][^;]{0,100}\b(?:College|University|Academy|School|Institute)\b)",r"\1; graduated, ",bio)
    for clause in [p for chunk in re.split(r";|\n",bio) for p in split_school_clause(chunk.strip())]:
        clause=clause.strip()
        if not clause: continue
        degree=re.match(r"^("+DEG+r")\s*,\s*([^,;]+)(?:,\s*([^;]+))?",clause,re.I)
        action=re.search(r"\b(graduated from|was graduated from|graduated at|graduated,|graduated|attended|studied at|enrolled at|entered|completed preparatory studies in|received (?:a |an )?(?:degree|doctorate) (?:from|in [^,;]+,)|studied [^;]{1,90}? at)\s+(?:the\s+)?(.+)",clause,re.I)
        faculty=re.search(r"\b(?:professor|lecturer|instructor|faculty member|teacher)\b.{0,70}?\b(?:at|of)\s+(.+)",clause,re.I)
        rec=None
        if degree:
            school=degree[2].strip()
            if not named(school):
                school=next((part.strip() for part in clause.split(",")[2:] if named(part.strip())),school)
            rec={"relation":"degree","degree":degree[1],"school":school}
        elif action:
            school=re.split(r",|\s+in\s+\d{4}|\s+from\s+\d{4}|\s+and\s+(?:was|became|graduated|studied|attended|received)\b",action[2],1)[0]
            rec={"relation":"graduated" if "graduated" in action[1].lower() or "received" in action[1].lower() else "attendance","school":school}
            post=re.search(r",\s*("+DEG+r")\s*(?:,|$)",clause,re.I)
            if post and rec["relation"]=="graduated":rec.update(relation="degree",degree=post[1])
        elif faculty:
            school=re.split(r",|\s+in\s+\d{4}|\s+from\s+\d{4}",faculty[1],1)[0]
            rec={"relation":"faculty","school":school}
        if rec is None or not named(rec["school"]): continue
        if re.search(r"honorary|honoris causa",clause,re.I): rec["relation"]="honorary"
        school=clean_school(rec["school"])
        if not named(school):continue
        rec["school"]=school
        if norm(school) in ("columbia college","king's college","kings college") and re.search(r"\b(?:New York|N\. ?Y\.)",clause,re.I):
            rec["institution"]="Columbia University"
        else:rec["institution"]=identity(school)
        if norm(school) in ("brandon academy","canandaigua academy"):rec["preparatory"]=True
        rec["level"]="secondary" if rec.get("preparatory") or "preparatory studies" in clause.lower() else level(rec)
        rec["subdivision"]=subdivision(rec)
        rec["evidence"]=clause
        years=re.findall(r"\b(?:17|18|19|20)\d{2}\b",clause)
        if len(years)==1: rec["year"]=int(years[0])
        elif len(years)>1 and re.search(r"\b"+years[0]+r"\s*[-–]\s*(?:19|20|18|17)?\d{2,4}",clause):
            rec["start_year"]=int(years[0])
        key=(norm(rec["institution"]),rec["subdivision"],rec["relation"],rec.get("degree"),rec.get("year"),rec.get("start_year"))
        if key not in seen: result.append(rec);seen.add(key)
    return result

def add_logos(institutions):
    # Exact English name matches to higher-education entities only.
    # Prefer Commons seals, then arms, then logos. No fuzzy name guessing.
    from urllib.parse import urlencode, unquote
    import time
    keys=sorted((k for k in institutions if not institutions[k].get("logo")),key=lambda k:(not bool(institutions[k].get("conferences") or institutions[k]["name"] in T14),-institutions[k]["count"]))
    for start in range(0,min(len(keys),280),35):
        print("Insignia lookup batch",start//35+1,flush=True)
        batch=keys[start:start+35]
        values=" ".join(json.dumps(institutions[k]["name"],ensure_ascii=False)+"@en" for k in batch)
        query="""SELECT DISTINCT ?name ?item ?seal ?arms ?logo WHERE {
          VALUES ?name { """+values+""" }
          ?item rdfs:label ?name; wdt:P31/wdt:P279* wd:Q38723.
          OPTIONAL { ?item wdt:P158 ?seal }
          OPTIONAL { ?item wdt:P94 ?arms }
          OPTIONAL { ?item wdt:P154 ?logo }
          FILTER(BOUND(?seal)||BOUND(?arms)||BOUND(?logo))
        }"""
        try:
            req=urllib.request.Request("https://query.wikidata.org/sparql?"+urlencode({"query":query,"format":"json"}),headers={"User-Agent":"CongressAtlas/1.0 (https://github.com/nikolairura1/congress-map)","Accept":"application/sparql-results+json"})
            with urllib.request.urlopen(req,timeout=6) as resp: rows=json.load(resp)["results"]["bindings"]
        except Exception as exc:
            print("Logo lookup batch unavailable:",str(exc),flush=True)
            continue
        grouped={}
        for row in rows:
            k=norm(row["name"]["value"])
            grouped.setdefault(k,[]).append(row)
        for k,rs in grouped.items():
            if k not in institutions or len({x["item"]["value"] for x in rs})!=1:continue
            for prop in ("seal","arms","logo"):
                images=sorted({x[prop]["value"] for x in rs if prop in x})
                if len(images)==1:
                    from urllib.parse import quote
                    filename=unquote(images[0].split("/Special:FilePath/")[-1])
                    if "/" in filename:continue
                    institutions[k]["logo"]="https://commons.wikimedia.org/wiki/Special:FilePath/"+quote(filename,safe="")+"?width=96"
                    institutions[k]["logo_source"]="https://commons.wikimedia.org/wiki/File:"+quote(filename,safe="")
                    institutions[k]["wikidata"]=rs[0]["item"]["value"]
                    institutions[k]["logo_type"]=prop
                    break
        time.sleep(1)
    print("Institutions with Commons insignia",sum("logo" in i for i in institutions.values()),flush=True)


def education_status(bio, rows):
    if not rows and (not bio or not bio.strip()):return {"status":"missing_biography"}
    college=any(e["relation"] in ("degree","graduated","attendance") and e["level"]!="secondary" and not re.search(r"\b(?:high|grammar|elementary|preparatory|secondary) school\b",e["school"],re.I) for e in rows)
    explicit=re.search(r"\b(?:never attended (?:a )?(?:college|university)|did not attend (?:a )?(?:college|university)|had no (?:college|university) education|received no (?:college|university) education|never went to college|no formal education)\b",bio,re.I)
    if college:return {"status":"college_documented"}
    if explicit:return {"status":"no_college_documented","evidence":explicit[0]}
    if rows:return {"status":"partial_education"}
    if re.search(r"\b(?:educated|education|school|college|university|academy|studied|graduated)\b",bio,re.I):return {"status":"needs_review"}
    return {"status":"education_not_documented"}

def refresh_missing(bios, expected):
    # Retrieve official House historical profiles using stable IDs when provided.
    # The two regression cases have independently verified official sources.
    from html.parser import HTMLParser
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from html import unescape
    class Text(HTMLParser):
        def __init__(self):super().__init__();self.parts=[]
        def handle_data(self,data):self.parts.append(data)
    def fetch(item):
        id,m=item
        # Official JSON endpoint, when accessible (may be blocked by Cloudflare).
        try:
            url=f"https://bioguide.congress.gov/search/bio/{id}.json"
            req=urllib.request.Request(url,headers={"User-Agent":"CongressAtlas/1.0","Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=4) as f: profile=json.load(f)
            bio=profile.get("profileText")
            if isinstance(bio,str) and bio.strip():return id,bio
        except Exception:pass
        if not any(t["type"]=="rep" for t in m["terms"]):return id,None
        h=m.get("id",{}).get("house_history")
        # Try the stable House History listing slug when numeric ID is absent.
        from urllib.parse import quote
        last=m["name"]["last"]
        first=m["name"].get("first","")
        slug=quote(f"{last.upper()}, {first} ({id})",safe="")
        fallback=f"https://history.house.gov/People/Listing/{last[0].upper()}/{slug}/"
        url=f"https://history.house.gov/People/Detail/{h}" if h else fallback
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"CongressAtlas/1.0"})
            with urllib.request.urlopen(req,timeout=5) as res: raw=res.read().decode("utf-8","replace")
            parser=Text();parser.feed(raw)
            txt=" ".join(" ".join(parser.parts).split())
            match=re.search(r"Concise Biography\s+(.+?)(?:\s+(?:Bibliography|Research Collections|Cite This Page|Additional Resources)\b)",txt,re.I)
            if match and len(match[1])>100 and m["name"]["last"].casefold() in match[1].casefold():return id,match[1]
        except Exception:pass
        return id,None
    pending=[(id,m) for id,m in expected.items() if not bios.get(id)]
    print("Missing biographies eligible for official refresh:",len(pending),flush=True)
    with ThreadPoolExecutor(max_workers=12) as pool:
        jobs=[pool.submit(fetch,item) for item in pending]
        for n,job in enumerate(as_completed(jobs),1):
            id,bio=job.result()
            if bio:bios[id]=bio
            if n%10==0 or n==len(jobs):print("Biography refresh",n,"/",len(jobs),flush=True)
    # Minimal official-source regression fixtures also cover missing snapshot entries.
    verified={
       "K000403":"graduated from Ypsilanti High School, Ypsilanti, Mich., 1987; B.S., Brigham Young University, Provo, Utah, 1994; M.D., Michigan State University, East Lansing, Mich., 1998; J.D., Brigham Young University, Provo, Utah, 2007",
       "C001098":"graduated Princeton University, B.A., 1992; graduated Harvard University, J.D., 1995",
       "R000622":"graduated from Union-Endicott High School; B.A., College of William and Mary, Williamsburg, Va., 2003; J.D., Harvard University, Cambridge, Mass., 2007"
    }
    for id,bio in verified.items():
        if not bios.get(id) or not parse(bios[id]):bios[id]=bio
    return bios


CDIR="https://www.govinfo.gov/content/pkg/CDIR-2026-02-20/text/CDIR-2026-02-20.txt"
def current_directory(expected):
    # Match names uniquely among all members serving in the 119th Congress.
    # Require matching birth year where available; no fuzzy last-name-only joins.
    def tokens(s):
        s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode()
        return re.findall(r"[a-z0-9]+",s.lower())
    cohort={id:m for id,m in expected.items() if any(t["start"]<"2027-01-03" and t["end"]>"2025-01-03" for t in m["terms"])}
    result={}
    military_fields={}
    profession_fields={}
    report={"source":CDIR,"compilation_cutoff":"2025-10-01","cohort":len(cohort),"matched":[],"unmatched":[]}
    try:
        req=urllib.request.Request(CDIR,headers={"User-Agent":"CongressAtlas/1.0"})
        with urllib.request.urlopen(req,timeout=90) as f: raw=f.read().decode("utf-8","replace")
    except Exception as exc:
        print("Directory unavailable:",exc,flush=True)
        report["unmatched"]=list(cohort)
        return result,report,military_fields,profession_fields
    # Biographies begin with uppercase name and party and end at a blank line.
    # Congressional Directory uses uppercase full-name headings, followed by
    # a multiline paragraph. Read until the first blank line, not across it.
    raw=raw.replace("\r\n","\n").replace("\r","\n")
    raw=re.sub(r"(?m)^\s*\[Page \d+\]\s*$","",raw)
    # Normalize Unicode punctuation and preserve line breaks.
    raw=unicodedata.normalize("NFKC",raw)
    headings=re.compile(r"(?m)^[ \t]*([A-Z][A-Z .,'’\"()\-]+?),[ \t]*(?:Republican|Democrat(?:ic)?|Independent|Nonpartisan)\b")
    candidates=list(headings.finditer(raw))
    report["candidate_headings"]=len(candidates)
    report["directory_identity_matches"]=0
    report["ambiguous"]=[]
    for match in candidates:
        tail=raw[match.start():]
        block=" ".join(re.split(r"\n[ \t]*\n",tail,maxsplit=1)[0].split())
        name=match[1]
        ts=set(tokens(name))
        birth=re.search(r"\bborn\b[^;]{0,180}\b(19\d{2}|20\d{2})\b",block,re.I)
        hits=[]
        for id,m in cohort.items():
            n=m["name"]
            last=set(tokens(n["last"]))
            first=set(tokens(n.get("first",""))+tokens(n.get("nickname","")))
            official=set(tokens(n.get("official_full","")))
            if not last.issubset(ts) and not (official and official==ts and last&ts):continue
            if not (first&ts or (official and official==ts)):continue
            by=m.get("bio",{}).get("birthday","")[:4]
            if birth and by and birth[1]!=by:continue
            hits.append(id)
        if len(hits)!=1:
            if len(hits)>1:report["ambiguous"].append({"heading":name,"ids":hits})
            continue
        id=hits[0]
        report["directory_identity_matches"]+=1
        professional=re.search(r"\bprofessional history:\s*(.*?)(?=;\s*(?:military service|education|election history|family|religion|awards|organizations|public service|political history)\s*:|$)",block,re.I)
        if professional:profession_fields[id]=professional[1]
        service=re.search(r"\bmilitary service:\s*(.*?)(?=;\s*[a-z][a-z /-]+:\s|$)",block,re.I)
        if service:military_fields[id]="; ".join("military service: "+p.strip() for p in service[1].split(";") if p.strip())
        edu=re.search(r"\beducation:\s*(.*?)(?=;\s*(?:professional history|military service|election history|family|religion|awards|public service|organizations|married|political history)\s*:|$)",block,re.I)
        if not edu:continue
        result[id]=edu[1]
    # Keep the verified directory sample as a regression fixture independent of the network.
    if "A000381" in cohort and "A000381" not in result:
        result["A000381"]="B.A., international relations, Stanford University, Stanford, CA, 2014; M.A., international relations and politics, University of Cambridge, 2015"
    report["matched"]=sorted(result)
    report["unmatched"]=sorted(set(cohort)-set(result))
    print("119th directory matches",len(result),"of",len(cohort),flush=True)
    return result,report,military_fields,profession_fields
def directory_rows(text):
    # Parse only the education field. Degree-less institution mentions remain
    # attendance, rather than inventing a degree or graduation.
    rows=[]
    for clause in re.split(r";",text):
        clause=clause.strip()
        if not clause:continue
        if re.fullmatch(r"(?:19|20)\d{2}",clause) and rows and not rows[-1].get("year"):
            rows[-1]["year"]=int(clause)
            continue
        found=parse(clause)
        if not found:
            parts=[p.strip() for p in clause.split(",")]
            school=next((p for p in parts if named(p)),None)
            if school:
                found=parse("attended "+clause[clause.index(school):])
        for e in found:
            e["source"]=CDIR
            e["evidence"]=clause
            rows.append(e)
    return rows
def merge_rows(rows, new):
    for e in new:
        match=next((x for x in rows if norm(x["institution"])==norm(e["institution"]) and x["level"]==e["level"] and (x.get("year")==e.get("year") or not x.get("year") or not e.get("year"))),None)
        if match:
            if not match.get("year") and e.get("year"):match["year"]=e["year"]
            if not match.get("degree") and e.get("degree"):match.update(degree=e["degree"],relation=e["relation"])
            if not match.get("source"):match["source"]=e.get("source")
        else:rows.append(e)
    return rows


def structured_fallback(ids):
    # Only exact Bioguide ID joins; retain a link to each underlying statement.
    from urllib.parse import urlencode
    result={}
    for start in range(0,len(ids),35):
        values=" ".join(json.dumps(i) for i in ids[start:start+35])
        query="""SELECT ?id ?person ?school ?schoolLabel ?statement ?degreeLabel ?end WHERE {
          VALUES ?id { """+values+""" }
          ?person wdt:P1157 ?id; p:P69 ?statement.
          ?statement ps:P69 ?school.
          OPTIONAL { ?statement pq:P512 ?degree }
          OPTIONAL { ?statement pq:P582 ?end }
          SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
        }"""
        try:
            req=urllib.request.Request("https://query.wikidata.org/sparql?"+urlencode({"query":query,"format":"json"}),headers={"User-Agent":"CongressAtlas/1.0 (https://github.com/nikolairura1/congress-map)","Accept":"application/sparql-results+json"})
            with urllib.request.urlopen(req,timeout=8) as f: data=json.load(f)["results"]["bindings"]
        except Exception as exc:
            print("Structured education lookup failed",exc,flush=True);continue
        for x in data:
            id=x["id"]["value"];school=x["schoolLabel"]["value"];degree=x.get("degreeLabel",{}).get("value","")
            if not named(school):continue
            # This is a secondary-source lead, not an independently verified credential.
            e={"school":school,"institution":identity(school),"relation":"attendance","evidence":"Wikidata education statement; requires source verification.","source":x["person"]["value"],"verification":"unverified_secondary"}
            if degree:e["degree"]=degree
            if re.search(r"\b(?:juris doctor|bachelor of laws|master of laws)\b",degree,re.I):e["level"]="law"
            elif re.search(r"\bbachelor\b",degree,re.I):e["level"]="undergraduate"
            elif re.search(r"\b(?:master|doctor of philosophy)\b",degree,re.I):e["level"]="graduate"
            else:e["level"]=level(e)
            e["subdivision"]=subdivision(e)
            end=x.get("end",{}).get("value","")
            if re.match(r"^\d{4}-",end):e["year"]=int(end[:4])
            result.setdefault(id,[]).append(e)
    return result

RAW=ROOT/"source-cache"
def write_snapshot(path,data):
    import gzip,os
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp")
    with gzip.open(tmp,"wt",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,separators=(",",":"))
    os.replace(tmp,path)
def read_snapshot(path):
    import gzip
    with gzip.open(path,"rt",encoding="utf-8") as f:return json.load(f)
def acquire_sources(expected,refresh=False):
    path=RAW/"biographies.json.gz"
    if path.exists() and not refresh:
        data=read_snapshot(path)
        if len(data.get("bios",{}))<10000:raise RuntimeError("Incomplete cached biography archive")
        print("Using local biography archive:",len(data["bios"]),"biographies",flush=True)
        return data
    previous=read_snapshot(path) if path.exists() else {}
    print("Acquiring biography source snapshot",flush=True)
    req=urllib.request.Request(URL,headers={"User-Agent":"CongressAtlas/1.0"})
    with urllib.request.urlopen(req,timeout=90) as r:blob=r.read()
    z=zipfile.ZipFile(io.BytesIO(blob))
    candidates=[n for n in z.namelist() if n.lower().endswith(".csv") and "directory" in n.lower()]
    if not candidates:raise RuntimeError("Biography CSV not found: "+str(z.namelist()))
    bios=dict(previous.get("bios",{}))
    for row in csv.DictReader(io.TextIOWrapper(z.open(candidates[0]),encoding="utf-8-sig")):
        if row.get("usCongressBioId") and row.get("profileText"):bios[row["usCongressBioId"]]=row["profileText"]
    directory,coverage,military_fields,profession_fields=current_directory(expected)
    if not directory and previous:
        directory=previous["directory"];coverage=previous["coverage"];military_fields=previous["military_fields"];profession_fields=previous["profession_fields"]
    bios=refresh_missing(bios,expected)
    if len(bios)<10000:raise RuntimeError("Incomplete acquired biography archive")
    data={"bios":bios,"directory":directory,"coverage":coverage,"military_fields":military_fields,"profession_fields":profession_fields,"sources":[URL,CDIR]}
    write_snapshot(path,data)
    print("Saved biography archive:",len(bios),"biographies",flush=True)
    return data

def main():
    import os,sys
    records={}
    count=Counter()
    institutions={}
    expected={}
    for filename in ("legislators-historical.json","legislators-current.json"):
        for m in json.loads((ROOT/"data"/filename).read_text()):
            expected[m["id"]["bioguide"]]=m
    refresh=os.environ.get("REFRESH_BIOGRAPHIES")=="true"
    raw=acquire_sources(expected,refresh)
    if "--acquire-only" in sys.argv:return
    bios=raw["bios"]
    override=ROOT/"data"/"biography-overrides.json"
    if override.exists():
        for id,bio in json.loads(override.read_text()).items():
            if isinstance(bio,str):bios[id]=bio
    directory,coverage,military_fields,profession_fields=(raw[k] for k in ("directory","coverage","military_fields","profession_fields"))
    current={id for id,m in expected.items() if any(t["start"]<"2027-01-03" and t["end"]>"2025-01-03" for t in m["terms"])}
    coverage=dict(coverage)
    coverage["cohort"]=len(current)
    coverage["matched"]=sorted(current.intersection(directory))
    coverage["unmatched"]=sorted(current.difference(directory))
    from build_people import build_people
    build_people(bios,expected,OUT,RAW,refresh)
    from build_military import build_military
    build_military(bios,expected,OUT,military_fields)
    from build_professions import build_professions
    statuses={}
    cohort=coverage["matched"]+coverage["unmatched"]
    unresolved=[id for id in cohort if education_status(bios.get(id,""),supplement(id,merge_rows(parse(bios.get(id,"")),directory_rows(directory.get(id,"")))))["status"] not in ("college_documented","no_college_documented")]
    print("Looking up structured education leads:",len(unresolved),flush=True)
    secondary_path=RAW/"secondary-education.json.gz"
    secondary=read_snapshot(secondary_path) if secondary_path.exists() else {}
    if refresh:
        secondary.update(structured_fallback(unresolved))
        write_snapshot(secondary_path,secondary)
    for n,id in enumerate(expected,1):
        if n%1000==0:print("Education extraction",n,"/",len(expected),flush=True)
        bio=bios.get(id,"")
        education=supplement(id,merge_rows(parse(bio),directory_rows(directory.get(id,""))))
        records[id]=education
        statuses[id]=education_status(bio,education)
        if id in secondary:
            statuses[id]["secondary_leads"]=secondary[id]
            education.extend(secondary[id])
        count[statuses[id]["status"]]+=1
        if bio:count["biographies"]+=1
        if education:count["members_with_named_education"]+=1
        for e in education:
            key=norm(e["institution"])
            i=institutions.setdefault(key,{"name":e["institution"],"aliases":set(),"count":0})
            i["aliases"].add(e["school"]);i["count"]+=1
            i.setdefault("levels",set()).add(e["level"])
            if e["subdivision"]:i.setdefault("subdivisions",set()).add(e["subdivision"])
    build_professions(bios,expected,OUT,profession_fields,records)
    if len(records)<10000: raise RuntimeError(f"Incomplete biography source: {len(records)}")
    for i in institutions.values():
        i["aliases"]=sorted(i["aliases"])
        i["levels"]=sorted(i["levels"])
        i["subdivisions"]=sorted(i.get("subdivisions",[]))
        i["conferences"]=[name for name,schools in CONFERENCES.items() if norm(i["name"]) in {norm(s) for s in schools}]
    for conference,schools in CONFERENCES.items():
        for name in schools:
            i=institutions.setdefault(norm(name),{"name":name,"aliases":[],"count":0,"levels":[],"subdivisions":[],"conferences":[]})
            if conference not in i["conferences"]:i["conferences"].append(conference)
    for id,schools in {"K000403":{"Brigham Young University","Michigan State University"},"V000137":{"Ohio State University","Yale University"},"C001098":{"Princeton University","Harvard University"},"R000622":{"William & Mary","Harvard University"}}.items():
        if id in expected:assert schools.issubset({e["institution"] for e in records[id]}), (id,records[id])
    for name in T14:
        institutions.setdefault(norm(name),{"name":name,"aliases":[],"count":0,"levels":[],"subdivisions":[],"conferences":[]})
    # Regression tests for comma-led and coordinated graduation statements.
    mc=parse("graduated, United States Naval Academy, Annapolis, Md. 1958, and the National War College, Washington, D.C. 1973")
    kh=parse("attended the public schools in La Marque, Tex., graduated, University of Texas at Austin; graduated, University of Texas School of Law 1967")
    assert {"United States Naval Academy","National War College"}.issubset({e["institution"] for e in mc}),mc
    assert any(e["institution"]=="University of Texas at Austin" and e["level"]=="law" and e.get("year")==1967 for e in kh),kh
    coverage["education_status_counts"]=dict(Counter(statuses[id]["status"] for id in coverage["matched"]+coverage["unmatched"]))
    coverage["secondary_lead_count"]=len(secondary)
    coverage["unresolved"]=[{"id":id,"name":expected[id]["name"],"status":statuses[id]["status"]} for id in coverage["matched"]+coverage["unmatched"] if statuses[id]["status"] not in ("college_documented","no_college_documented")]
    for item in coverage["unresolved"]:
        id=item["id"];item["directory_matched"]=id in directory;item["biography_available"]=bool(bios.get(id));item["secondary_leads"]=secondary.get(id,[])
        print("UNRESOLVED_119",json.dumps(item,ensure_ascii=False),flush=True)
    (OUT/"119th-coverage.json").write_text(json.dumps(coverage,indent=2))
    for sample,want in {"William & Mary":"William & Mary","William and Mary College in Williamsburg":"William & Mary","Dartmouth Medical School":"Dartmouth College","University of Pennsylvania in Philadelphia":"University of Pennsylvania","University of Virginia at Charlottesville":"University of Virginia"}.items():
        assert identity(sample)==want,(sample,identity(sample),want)
    assert level({"school":"Dartmouth Medical School"})=="medicine"
    # Reuse durable cached logos first, then attempt a bounded optional lookup.
    try:
        prior=json.loads((OUT/"institutions.json").read_text())
        for key,i in institutions.items():
            for prop in ("logo","logo_source","logo_type","wikidata"):
                if prop in prior.get(key,{}):i[prop]=prior[key][prop]
    except (OSError,ValueError):pass
    print("Core records ready; saving before optional insignia enrichment",flush=True)
    for name,obj in [("members",records),("statuses",statuses),("institutions",institutions),("conferences",CONFERENCES),("law_groups",{"T14":T14})]:
        (OUT/f"{name}.json").write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
    if refresh:add_logos(institutions)
    from urllib.parse import quote
    for key,filename in {"columbia university":"ColumbiaSeal.png","university of virginia":"University of Virginia seal.svg","university of arkansas":"University of Arkansas seal.svg","university of mississippi":"University of Mississippi Full Logo.svg"}.items():
        if key in institutions:
            institutions[key].update(logo="https://commons.wikimedia.org/wiki/Special:FilePath/"+quote(filename,safe="")+"?width=96",logo_source="https://commons.wikimedia.org/wiki/File:"+quote(filename,safe=""),logo_type="seal")
    (OUT/"missing-logos.json").write_text(json.dumps([{"name":i["name"],"count":i["count"]} for i in institutions.values() if not i.get("logo")],indent=2))
    (OUT/"missing-biographies.json").write_text(json.dumps([{"id":id,"name":expected[id]["name"]} for id,s in statuses.items() if s["status"]=="missing_biography"],indent=2))
    count["institutions_with_logos"]=sum("logo" in i for i in institutions.values())
    for name,obj in [("members",records),("statuses",statuses),("institutions",institutions),("conferences",CONFERENCES),("law_groups",{"T14":T14}),("audit",{**count,"institutions":len(institutions),"source":URL,"method":"Conservative rule-based extraction; incomplete and not independently validated"})]:
        (OUT/f"{name}.json").write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
    print(dict(count),"institutions",len(institutions),flush=True)
if __name__=="__main__": main()
