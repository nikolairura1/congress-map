"""Extract documented legal and physician careers, independently of education."""
import json,re
from collections import Counter

PATTERNS={
 "Lawyers": re.compile(r"\b(?:admitted to (?:the |practice of law|practice before the )?(?:(?:[A-Z][a-z]+ )?bar|practice law)|(?:began|commenced|resumed|engaged in|entered|returned to) (?:the )?(?:practice of law|law practice|legal practice)|practi[cs](?:ed|ing|es) law|(?:a |an |as |was |became |is |worked as |served as )(?:(?:trial|civil rights|criminal defense|corporate|private practice|prosecuting|district|state|county|city|assistant|deputy|United States|U\.S\.) )*(?:lawyer|attorney|prosecutor|public defender|solicitor|barrister)\b|(?:district|county|city|state|United States|U\.S\.) attorney\b|attorney general\b|(?:lawyer|attorney|prosecutor|public defender|barrister)(?=\s*[,;:]|\s*$)|law partner\b|partner (?:in|at) (?:a |the )?law firm|(?:judge|justice) of (?:the )?[^;]{0,60}\bcourt\b)",re.I),
 "Physicians": re.compile(r"\b(?:practi[cs](?:ed|ing|es) medicine|(?:began|commenced|resumed|engaged in|entered|returned to) (?:the )?(?:practice of medicine|medical practice)|(?:a |an |as |was |became |is |worked as |served as )(?:(?:medical|military|army|navy|flight|general|family|emergency|orthopedic|orthopaedic|cardiac|thoracic|vascular|neurological|plastic|trauma|pediatric) )*(?:physician|surgeon|medical doctor|internist|cardiologist|pediatrician|psychiatrist|anesthesiologist|radiologist|neurologist|ophthalmologist|dermatologist|obstetrician|gynecologist|oncologist|urologist|neurosurgeon|pathologist|family practitioner)\b|(?:physician|surgeon|medical doctor|internist|cardiologist|pediatrician|psychiatrist|anesthesiologist|radiologist|neurologist|ophthalmologist|dermatologist|obstetrician|gynecologist|oncologist|urologist|neurosurgeon|pathologist)(?=\s*[,;:]|\s*$)|(?:medical|surgical) residency\b|(?:army|navy|military|flight) surgeon\b)",re.I)
}
RELATIVE=re.compile(r"\b(?:father|mother|husband|wife|son|daughter|brother|sister|grandfather|grandmother)\b.{0,35}\b(?:was|is|worked as|served as|became)\b",re.I)
EXCLUDE=re.compile(r"\b(?:aspiring|wanted to become|studied to become|never practiced|never practised|did not practice|did not practise|assistant to|secretary to|law clerk to|legal assistant to)\b",re.I)
# Additional common forms in the Congressional Biographical Directory.
LEGAL_EXTRA=re.compile(r"\b(?:admitted to (?:practice before |practice in |practice law in |the practice of law in )?(?:the )?(?:[a-z.]+\s+){0,5}bar\b|(?:began|commenced|resumed|continued|entered upon|engaged in) (?:the )?practice\b|practiced as (?:an? )?(?:attorney|lawyer)|private (?:law|legal) practice|(?:lawyer|attorney|counsel) (?:in|at|for|with|of) (?!the (?:house|senate) committee)[^;]+|(?:general|legal|corporate|special|assistant|deputy) counsel\b|(?:law|legal) practitioner\b|member of (?:the )?(?:[a-z.]+\s+){0,4}bar\b|law firm partner)\b",re.I)
MED_EXTRA=re.compile(r"\b(?:practiced as (?:a )?physician|medical practitioner|practiced (?:as a doctor|surgery)|licensed to practice medicine|physician (?:in|at|for|with) |medical practice in |residency in (?:surgery|medicine|pediatrics|psychiatry|radiology|anesthesiology|neurology|obstetrics))",re.I)
LAW_TRAINING=re.compile(r"\b(?:studied law|read law|law school|law degree|juris doctor|J\.?\s*D\.?|LL\.?\s*B\.?)\b",re.I)
MED_TRAINING=re.compile(r"\b(?:studied medicine|medical school|medical college|doctor of medicine|M\.?\s*D\.?)\b",re.I)
ELECTION=re.compile(r"\b(?:elected|appointed|chosen) (?:as (?:an? )?[a-z-]+ )?(?:to|a member of) (?:the )?(?:(?:[a-z]+[- ]?){0,12}(?:Congress(?:es)?|United States Senate|U\.?S\.? Senate|United States House of Representatives))\b",re.I)
POST=re.compile(r"\b(?:after (?:his |her |their )?(?:congressional service|leaving congress|retirement from congress)|following (?:his |her |their )?(?:congressional service|retirement)|subsequently|thereafter)\b",re.I)
def parse_professions(bio,source,first_term=None):
    out=[]
    chunks=[" ".join(x.split()) for x in re.split(r";|\n",bio or "")]
    election_idx=next((i for i,x in enumerate(chunks) if ELECTION.search(x)),None)
    for i,clause in enumerate(chunks):
        if not clause or RELATIVE.search(clause) or EXCLUDE.search(clause):continue
        for kind,pattern in PATTERNS.items():
            match=pattern.search(clause)
            if not match:
                match=(LEGAL_EXTRA if kind=="Lawyers" else MED_EXTRA).search(clause)
            if not match:continue
            if kind=="Lawyers" and re.search(r"\b(?:began|commenced|resumed|continued|engaged in) (?:the )?practice\b",match[0],re.I) and not LAW_TRAINING.search(" ".join(chunks[max(0,i-4):i+1])) and not re.search(r"\blaw\b",clause,re.I):continue
            if kind=="Physicians" and re.search(r"\b(?:veterinary|veterinarian|dental|dentist|oral surgeon|podiatr(?:ist|y)|chiropract(?:or|ic))\b",clause,re.I):continue
            tail=clause[match.end():match.end()+100]
            year=re.match(r"[\s,]*(?:in\s+|from\s+)?((?:17|18|19|20)\d{2})\b",tail,re.I)
            if not year:year=re.search(r"\bin ((?:17|18|19|20)\d{2})\b",tail,re.I)
            row={"profession":kind,"evidence":clause,"source":source}
            if year:row["year"]=int(year[1])
            if not year and first_term and not POST.search(clause):
                if re.search(r"\b(?:prior to|before) (?:his |her |their )?(?:election|entering congress|congressional service)\b",clause,re.I):
                    row["documented_by"]=first_term
                    row["date_basis"]="Explicitly before congressional service"
                elif election_idx is not None and i<election_idx and not re.search(r"\b(?:after|following) (?:his |her |their )?(?:election|service|retirement)\b",clause,re.I):
                    row["documented_by"]=first_term
                    row["date_basis"]="Career listed before first congressional election in chronological biography"
            if row not in out:out.append(row)
    return out


STATES=r"(?:Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming)"
LEG=r"(?:state (?:legislature|senate|house of representatives|house of delegates|house|assembly|general assembly)|"+STATES+r" (?:state )?(?:senate|house of representatives|house of delegates|assembly|general assembly|legislature)|(?:senate|house of representatives|house of delegates|general assembly|legislature) of (?:the state of )?"+STATES+r")"
DEPT=r"(?:State|Treasury|War|Defense|Justice|Interior|Agriculture|Commerce|Labor|Transportation|Energy|Education|Health and Human Services|Health, Education, and Welfare|Housing and Urban Development|Veterans Affairs|Homeland Security|the Navy|the Army|the Air Force)"
GOV_PATTERNS={
 "State legislature":re.compile(r"\b(?:(?:member of|elected to|served in|speaker of|president of|majority leader of|minority leader of) (?:the )?"+LEG+r"|state (?:senator|representative|assemblyman|assemblywoman|legislator|delegate)\b|"+LEG+r"(?=\s*[,;:]|\s+(?:17|18|19|20)\d{2}))",re.I),
 "State executive":re.compile(r"\b(?:(?:lieutenant |acting )?governor of (?:the (?:state|territory) of )?"+STATES+r"|(?:lieutenant |acting )?governor of (?:the )?[A-Z][a-z]+ Territory|(?:lieutenant |acting )?governor(?=\s*[,;:]|\s+(?:17|18|19|20)\d{2})|(?:state|"+STATES+r") (?:attorney general|treasurer|auditor|comptroller|controller|secretary of state|insurance commissioner|commissioner of agriculture|superintendent of public instruction)|(?:attorney general|treasurer|auditor|comptroller|controller|secretary of state) of (?:the state of )?"+STATES+r"|(?:chief of staff|counsel|adviser|advisor) to (?:the )?governor|(?:director|commissioner|secretary|administrator) of (?:the )?(?:state|"+STATES+r") department of [^;,]+)",re.I),
 "Federal executive":re.compile(r"\b(?:(?:vice )?president of the United States|(?:vice )?president of the U\.?S\.?|(?:U\.?S\.?|United States) (?:ambassador|attorney|marshal|postmaster general|trade representative)|(?:ambassador|minister|envoy) to [A-Z][a-z]+|(?:assistant |deputy |under )?secretary (?:of|for) (?:the )?"+DEPT+r"\b|(?:United States|U\.?S\.?|federal) (?:attorney general|agency administrator|commissioner)|(?:director|administrator|commissioner|chairman|chairwoman|chair|member) of (?:the )?(?:Federal Reserve Board|Federal Trade Commission|Securities and Exchange Commission|Federal Communications Commission|Central Intelligence Agency|Office of Management and Budget|Environmental Protection Agency|Federal Bureau of Investigation|Federal Election Commission|National Labor Relations Board|Civil Service Commission)|(?:White House|presidential) (?:chief of staff|counsel|adviser|advisor|assistant|staff member|staff)|(?:assistant|adviser|advisor|counsel|chief of staff) to the president|(?:worked|served|employed) (?:in|at|by|for) (?:the )?(?:U\.?S\.?|United States|federal) (?:Department of [^;,]+|agency))",re.I)
}
GOV_NEG=re.compile(r"\b(?:candidate for|ran for|unsuccessful|defeated for|nominee for|nominated for|campaign for|campaign manager|declined|did not serve|never served)\b",re.I)
def parse_government(bio,source):
    out=[]
    for clause in re.split(r";|\n",bio or ""):
        clause=" ".join(clause.split())
        if not clause or RELATIVE.search(clause) or GOV_NEG.search(clause):continue
        for kind,pattern in GOV_PATTERNS.items():
            for match in pattern.finditer(clause):
                prefix=clause[:match.start()]
                if re.search(r"\b(?:appointed|nominated|selected|designated) by (?:the )?$",prefix,re.I):continue
                if kind=="Federal executive" and (re.search(r"\bstate\s*$",prefix,re.I) or re.search(r"\bsecretary of state of\b",clause,re.I) or re.search(r"\b"+STATES+r"\s*$",prefix,re.I)):continue
                tail=clause[match.end():]
                yr=re.match(r"\s*(?:,\s*|\bin\s+|\bfrom\s+|\bof\s+|\bbetween\s+|\([^)]{0,45}\b)*((?:17|18|19|20)\d{2})\b",tail,re.I)
                row={"profession":kind,"office":match[0].strip(),"evidence":clause,"source":source}
                if yr:
                    row["year"]=int(yr[1])
                    span=re.match(r"\s*[-–—]\s*((?:17|18|19|20)\d{2}|\d{2})\b",tail[yr.end():])
                    if span:
                        end=int(span[1])
                        if end<100:end=(row["year"]//100)*100+end
                        if end>=row["year"]:row["end_year"]=end
                if row not in out:out.append(row)
    return out


def degree_professions(education,first):
    out=[]
    for e in education:
        if e.get("verification")=="unverified_secondary" or e.get("relation") not in ("degree","graduated"):continue
        degree=re.sub(r"[^a-z]","",e.get("degree","").lower())
        kind="Lawyers" if degree in ("jd","llb","bl","jurisdoctor","bacheloroflaws") or e.get("level")=="law" and e.get("relation")=="graduated" else "Physicians" if degree in ("md","do","mbbs","doctorofmedicine","doctorofosteopathicmedicine") or e.get("level")=="medicine" and e.get("relation")=="graduated" else None
        if not kind:continue
        row={"profession":kind,"qualification":"degree","source":e.get("source") or "https://bioguide.congress.gov/","evidence":"Professional education completed: "+e.get("school",e.get("institution",""))+" "+e.get("degree","")}
        if e.get("year"):row["year"]=int(e["year"])
        elif first:row.update(documented_by=first,date_basis="Undated completed professional education presumed before first congressional term")
        out.append(row)
    return out

# Official House biographies explicitly establish both graduation and private practice.
CONFIRMED_LAWYERS={
 "C001051":(1969,"https://history.house.gov/People/Detail/11770"),
 "G000581":(1996,"https://history.house.gov/People/Detail/15032440611"),
}

def build_professions(bios,expected,out,directory,education):
    rows={}; counts=Counter()
    for id,m in expected.items():
        first=min((t.get("legal_start") or t["start"] for t in m.get("terms",[])),default=None)
        items=parse_professions(bios.get(id,""),"https://bioguide.congress.gov/search/bio/"+id,first)
        items+=parse_professions(directory.get(id,""),"https://www.govinfo.gov/content/pkg/CDIR-2026-02-20/text/CDIR-2026-02-20.txt",first)
        items+=parse_government(bios.get(id,""),"https://bioguide.congress.gov/search/bio/"+id)
        items+=parse_government(directory.get(id,""),"https://www.govinfo.gov/content/pkg/CDIR-2026-02-20/text/CDIR-2026-02-20.txt")
        if id=="F000460":
            items+=parse_professions("J.D., St. Mary's University School of Law, San Antonio, Tex., 1989; lawyer, private practice; business owner; radio commentator; elected as a Republican to the One Hundred Twelfth and to the three succeeding Congresses","https://history.house.gov/People/Detail/13565",first)
        items+=degree_professions(education.get(id,[]),first)
        if id in CONFIRMED_LAWYERS:
            year,source=CONFIRMED_LAWYERS[id]
            items.append({"profession":"Lawyers","year":year,"qualification":"degree","source":source,"evidence":"Official House biography documents J.D. and subsequent private legal practice before Congress."})
        # A career with no date is presumed pre-Congress only when the biography
        # does not explicitly place it after the member's congressional service.
        for row in items:
            if row["profession"] in ("Lawyers","Physicians") and not row.get("year") and not row.get("documented_by") and first and not POST.search(row.get("evidence","")):
                row.update(documented_by=first,date_basis="Undated professional career presumed before first congressional term")
        rows[id]=items
        for p in {r["profession"] for r in items}:counts[p]+=1
    assert parse_professions("studied law; was admitted to the bar in 1836 and commenced practice","test")[0]["profession"]=="Lawyers"
    assert parse_professions("physician; practiced medicine in Ohio","test")[0]["profession"]=="Physicians"
    assert not parse_professions("graduated from law school in 1990; graduated from medical school in 1995","test")
    assert not parse_professions("father was a physician; dental surgeon; never practiced law","test")
    assert parse_government("member of the State senate 1840-1844","test")[0]["year"]==1840
    assert parse_government("governor of Ohio 1900-1904","test")[0]["profession"]=="State executive"
    assert parse_government("United States ambassador to France 1950-1953","test")[0]["profession"]=="Federal executive"
    assert not parse_government("unsuccessful candidate for governor of Texas; member of the United States Senate; served in the United States Army","test")
    for kind,minimum in (("State legislature",100),("State executive",20),("Federal executive",20)):
        assert counts[kind]>minimum,(kind,counts)
    assert parse_professions("J.D., St. Mary's University School of Law, 1989; lawyer, private practice; elected as a Republican to the One Hundred Twelfth Congress","test","2011-01-03")[0]["documented_by"]=="2011-01-03"
    assert not any("documented_by" in x for x in parse_professions("elected to the United States Senate; resumed the practice of law","test","1990-01-01"))
    if "F000460" in expected:assert any(x["profession"]=="Lawyers" and x.get("documented_by") for x in rows["F000460"]),rows["F000460"]
    for id,(year,source) in CONFIRMED_LAWYERS.items():
        if id in expected:assert any(x["profession"]=="Lawyers" and x.get("year",9999)<=year for x in rows[id]),rows[id]
    assert degree_professions([{"degree":"J.D.","relation":"degree","year":1996}],"2017-01-03")[0]["year"]==1996
    assert not degree_professions([{"level":"law","relation":"attendance"},{"degree":"J.D.","relation":"honorary"}],"2017-01-03")
    assert counts["Lawyers"]>100 and counts["Physicians"]>10,counts
    (out/"profession-members.json").write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")))
    (out/"profession-audit.json").write_text(json.dumps({"counts":dict(counts),"members":len(rows),"method":"Explicit occupation, completed qualifying professional degrees or civilian officeholding; candidacy and military service alone excluded. Undated professional backgrounds presumed before first term."},indent=2))
    print("Professional affiliations:",dict(counts),flush=True)
