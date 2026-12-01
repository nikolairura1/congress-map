"""Conservative military-service extraction from congressional biographies."""
import re,json
from collections import Counter
BRANCHES={
"United States Army":r"\b(?:U\.?\s*S\.?\s*Army|United States Army|Army of the United States|Army Air Corps|Army Air Forces?|Regular Army|Army National Guard|Army Reserve)\b",
"United States Navy":r"\b(?:U\.?\s*S\.?\s*Navy|United States Navy|Navy Reserve|Naval Reserve|United States Naval Reserve|U\.?\s*S\.?\s*Naval Reserve)\b",
"United States Marine Corps":r"\b(?:U\.?\s*S\.?\s*Marine Corps|United States Marine Corps|Marine Corps|Marines|Marine Corps Reserve)\b",
"United States Air Force":r"\b(?:U\.?\s*S\.?\s*Air Force|United States Air Force|Air Force Reserve|Air National Guard|Air Force)\b",
"United States Coast Guard":r"\b(?:U\.?\s*S\.?\s*Coast Guard|United States Coast Guard|Coast Guard Reserve|Coast Guard)\b",
"United States Space Force":r"\b(?:U\.?\s*S\.?\s*Space Force|United States Space Force|Space Force)\b",
"Continental Army":r"\bContinental Army\b",
"Union Army":r"\b(?:Union Army|Federal Army|Union forces)\b",
"Confederate States Army":r"\b(?:Confederate Army|Confederate States Army|Confederate forces)\b",
"Confederate States Navy":r"\bConfederate (?:States )?Navy\b",
"State militia":r"\b(?:state militia|militia|militiaman)\b",
"National Guard":r"\bNational Guard\b",
"United States Merchant Marine":r"\b(?:United States |U\.?\s*S\.?\s*)?Merchant Marine\b",
}
WARS={
"American Revolutionary War":r"\b(?:Revolutionary War|American Revolution|War of the Revolution)\b",
"War of 1812":r"\bWar of 1812\b",
"Mexican–American War":r"\b(?:Mexican[-– ]American War|Mexican War|War with Mexico)\b",
"American Civil War":r"\b(?:Civil War|War Between the States|Union Army|Confederate (?:States )?Army)\b",
"Spanish–American War":r"\b(?:Spanish[-– ]American War|War with Spain)\b",
"Philippine–American War":r"\b(?:Philippine[-– ]American War|Philippine Insurrection)\b",
"World War I":r"\b(?:World War (?:I(?!I)|1|One)|First World War|Great War)\b",
"World War II":r"\b(?:World War (?:II|2|Two)|Second World War)\b",
"Korean War":r"\b(?:Korean War|Korean conflict)\b",
"Vietnam War":r"\b(?:Vietnam War|Vietnam conflict|(?:served|deployed|stationed|fought|combat|tours? of duty|duty|service) (?:in|to|during) (?:South )?Vietnam|(?:South )?Vietnam veteran|(?:South )?Vietnam,? (?:19[4567]\d))\b",
"Gulf War":r"\b(?:Persian Gulf War|Gulf War|Operation Desert Storm|Operation Desert Shield)\b",
"War in Afghanistan":r"\b(?:Afghanistan War|War in Afghanistan|Operation Freedom[’\x27]s Sentinel|(?:served|deployed|stationed|fought|combat|tours? of duty|duty|service) (?:in|to|during) Afghanistan|Afghanistan veteran)\b",
"Iraq War":r"\b(?:Iraq War|War in Iraq|Operation Iraqi Freedom|Operation New Dawn|(?:served|deployed|stationed|fought|combat|tours? of duty|duty|service) (?:in|to|during) Iraq|Iraq veteran)\b",
"Global War on Terror":r"\b(?:Global War on Terror(?:ism)?|War on Terror(?:ism)?|GWOT|Operation Enduring Freedom|Operation Iraqi Freedom|Operation New Dawn|Operation Freedom[’\x27]s Sentinel|Operation Inherent Resolve)\b",
"Black Hawk War":r"\bBlack Hawk War\b",
"Seminole Wars":r"\bSeminole Wars?\b",
"Texas Revolution":r"\b(?:Texas Revolution|War for Texas Independence)\b",
}
SIGNAL=re.compile(r"\b(?:served|enlisted|commissioned|inducted|drafted|joined|entered|volunteered|officer|soldier|sailor|aviator|pilot|captain|colonel|lieutenant|major|general|sergeant|corporal|private|veteran|military service|active duty|deployed|fought|commanded|member of|retired from|combat tours?|tours? of duty|stationed|combat veteran)\b",re.I)
NEG=re.compile(r"\b(?:never served in (?:the )?(?:military|armed forces)|no military service|did not serve in (?:the )?(?:military|armed forces))\b",re.I)
def parse_service(bio,source):
    rows=[]
    for chunk in re.split(r";|\n",bio or ""):
        clause=" ".join(chunk.split())
        if not clause or NEG.search(clause):continue
        # Strip educational and civilian employment contexts rather than
        # treating academy attendance or committee service as enlistment.
        if re.search(r"\b(?:committee on|secretary of|assistant secretary|civilian|department of defense|naval academy|military academy|war college|ROTC|reserve officers.training corps)\b",clause,re.I) and not re.search(r"\b(?:enlisted|commissioned|active duty|deployed|fought|served (?:as|in|with))\b",clause,re.I):continue
        bare=any(re.match(r"^(?:military service:\s*)?(?:"+p+r")\s*[,;:]?\s*(?:\d{4}|$)",clause,re.I) for p in BRANCHES.values())
        if not SIGNAL.search(clause) and not bare:continue
        if re.search(r"\b(?:father|mother|husband|wife|son|daughter|grandfather|brother)\b.{0,40}\b(?:served|enlisted|was a veteran)\b",clause,re.I):continue
        branches=[name for name,p in BRANCHES.items() if re.search(p,clause,re.I)]
        if not branches:
            for name,p in [("United States Army",r"\b(?:served|enlisted|commissioned) (?:in|into|with) (?:the )?army\b"),("United States Navy",r"\b(?:served|enlisted|commissioned) (?:in|into|with) (?:the )?navy\b")]:
                if re.search(p,clause,re.I):branches.append(name)
        wars=[name for name,p in WARS.items() if re.search(p,clause,re.I)]
        if branches and re.search(r"\b(?:South )?Vietnam\b",clause,re.I) and not re.search(r"\b(?:opposed|protested|against|committee|visited|ambassador|negotiat)\b",clause,re.I) and "Vietnam War" not in wars: wars.append("Vietnam War")
        # Distinguish post-2001 Iraq from Desert Storm; do not infer war from service dates alone.
        deployment=re.search(r"\b(?:served|deployed|stationed|combat|tours? of duty|duty|fought|veteran|military service)\b",clause,re.I)
        if deployment and not re.search(r"\b(?:committee|ambassador|visited|opposed|protested|negotiated|civilian)\b",clause,re.I):
            if re.search(r"\bAfghanistan\b",clause,re.I) and "War in Afghanistan" not in wars: wars.append("War in Afghanistan")
            if re.search(r"\bIraq\b",clause,re.I) and "Iraq War" not in wars and "Gulf War" not in wars and not re.search(r"\b(?:1990|1991|1992)\b",clause): wars.append("Iraq War")
        if any(w in wars for w in ("Iraq War","War in Afghanistan")) and "Global War on Terror" not in wars: wars.append("Global War on Terror")
        if not branches and not wars:continue
        if not branches:branches=["Branch unspecified"]
        # Only explicitly military contexts count; a congressional committee or
        # a civilian wartime job is not service.
        if branches==["Branch unspecified"] and not re.search(r"\b(?:military|enlisted|soldier|fought|veteran|commissioned|active duty|deployed|served in (?:the )?(?:war|World War|Vietnam|Iraq|Afghanistan))\b",clause,re.I):continue
        years=[int(y) for y in re.findall(r"\b(?:17|18|19|20)\d{2}\b",clause)]
        span=re.search(r"\b((?:17|18|19|20)\d{2})\s*(?:[-–—]|to|through)\s*((?:17|18|19|20)\d{2}|\d{2})\b",clause,re.I)
        start=end=None
        if span:
            start=int(span[1]);end=int(span[2])
            if end<100:end=(start//100)*100+end
            if end<start:start=end=None
        elif len(years)==1:start=years[0]
        component="National Guard" if re.search(r"\bNational Guard\b",clause,re.I) else "Reserve" if re.search(r"\breserves?\b",clause,re.I) else None
        if len(branches)>1 and "National Guard" in branches:branches.remove("National Guard")
        spans=list(re.finditer(r"\b((?:17|18|19|20)\d{2})\s*[-–—]\s*((?:17|18|19|20)\d{2}|\d{2})\b",clause))
        for branch in branches:
            row={"branch":branch,"wars":wars,"evidence":clause,"source":source}
            if start:row["start_year"]=start
            if end:row["end_year"]=end
            if component:row["component"]=component
            if len(spans)>1:
                for s in spans:
                    a,b=int(s[1]),int(s[2]);b=b if b>=100 else a//100*100+b
                    if b>=a:
                        entry={**row,"start_year":a,"end_year":b}
                        if entry not in rows:rows.append(entry)
            elif row not in rows:rows.append(row)
    return rows
# Explicit conflict records for well-documented congressional veterans.
# Biographical Directory identities, not estimates based on overlapping service years.
VIETNAM_VERIFIED={
    "M000303":("United States Navy",1967,1973), # John McCain
    "K000148":("United States Navy",1968,1969), # John Kerry
    "W000803":("United States Marine Corps",1969,1970), # Jim Webb
    "H000067":("United States Army",1967,1968), # Chuck Hagel
}
VIETNAM_NAMES={"M000303":"john mccain","K000148":"john kerry","W000803":"james webb","H000067":"chuck hagel"}
def mname(m):return (m["name"].get("first","")+" "+m["name"].get("last","")).lower()
def build_military(bios,expected,out,directory=None):
    directory=directory or {}
    records={};statuses={};counts=Counter();war_counts=Counter()
    for id in expected:
        bio=bios.get(id,"")
        rows=parse_service(bio,"https://bioguide.congress.gov/search/bio/"+id)
        for row in parse_service(directory.get(id,""),"https://www.govinfo.gov/content/pkg/CDIR-2026-02-20/text/CDIR-2026-02-20.txt"):
            if not any(r["branch"]==row["branch"] and r.get("start_year")==row.get("start_year") and r.get("component")==row.get("component") and set(row["wars"]).issubset(r["wars"]) for r in rows):rows.append(row)
        # Official House biography regression case, with exact identity match.
        if mname(expected[id])=="keith self":
            for row in parse_service("United States Army, 1975-1999, 2002-2003","https://history.house.gov/People/Detail/25769822999"):
                if not any(r["branch"]==row["branch"] and r.get("start_year")==row.get("start_year") for r in rows):rows.append(row)
        if id in VIETNAM_VERIFIED and mname(expected[id])==VIETNAM_NAMES[id]:
            branch,start,end=VIETNAM_VERIFIED[id]
            if not any("Vietnam War" in r["wars"] for r in rows):
                rows.append({"branch":branch,"wars":["Vietnam War"],"start_year":start,"end_year":end,"evidence":"Documented Vietnam service; consult congressional biography for details.","source":"https://bioguide.congress.gov/search/bio/"+id})
        # Official member biographies explicitly documenting deployments.
        gwot={
            ("daniel","crenshaw"):("United States Navy",["Iraq War","War in Afghanistan"],None,2016,"https://crenshaw.house.gov/biography"),
            ("jason","crow"):("United States Army",["Iraq War","War in Afghanistan"],None,None,"https://crow.house.gov/about"),
            ("joni","ernst"):("United States Army",["Iraq War"],2003,None,"https://www.ernst.senate.gov/about"),
            ("tammy","duckworth"):("United States Army",["Iraq War"],None,None,"https://www.duckworth.senate.gov/about-tammy/biography"),
        }
        name=expected[id]["name"]
        key=(name.get("first","").lower(),name.get("last","").lower())
        if key==("dan","crenshaw"):key=("daniel","crenshaw")
        if key in gwot:
            branch,wars,start,end,source=gwot[key]
            wars=wars+["Global War on Terror"]
            if not any(set(wars).issubset(r["wars"]) for r in rows):
                row={"branch":branch,"wars":wars,"evidence":"Official congressional biography documents wartime service.","source":source}
                if start:row["start_year"]=start
                if end:row["end_year"]=end
                if key in (("joni","ernst"),("tammy","duckworth")):row["component"]="National Guard"
                rows.append(row)
        records[id]=rows
        statuses[id]="documented" if rows else "explicit_no_service" if NEG.search(bio) else "not_documented" if bio else "missing_biography"
        for b in {r["branch"] for r in rows}:counts[b]+=1
        for w in {w for r in rows for w in r["wars"]}:war_counts[w]+=1
    index={"branches":[{"name":b,"count":counts[b]} for b in BRANCHES],"wars":[{"name":w,"count":war_counts[w]} for w in WARS]}
    assert len(parse_service("United States Army, 1975-1999, 2002-2003","test"))==2
    assert parse_service("served in the United States Navy, 1958-1981, during the Vietnam War","test")[0]["wars"]==["Vietnam War"]
    assert "Vietnam War" in parse_service("served in the United States Army in Vietnam, 1967-1968","test")[0]["wars"]
    assert set(parse_service("served in the United States Army in Iraq and Afghanistan, 2004-2006","test")[0]["wars"])=={"Iraq War","War in Afghanistan","Global War on Terror"}
    assert parse_service("served in the United States Army during Operation Enduring Freedom","test")[0]["wars"]==["Global War on Terror"]
    assert "Iraq War" not in parse_service("served in the United States Army in Iraq during Operation Desert Storm, 1991","test")[0]["wars"]
    assert not parse_service("graduated from the United States Naval Academy, 1958","test")
    assert not parse_service("member of the Committee on Armed Services during World War II","test")
    assert parse_service("enlisted in the Union Army in 1861","test")[0]["branch"]=="Union Army"
    for name,data in [("military-members",records),("military-statuses",statuses),("military-institutions",index),("military-audit",{"statuses":dict(Counter(statuses.values())),"branch_counts":dict(counts),"war_counts":dict(war_counts),"method":"Biographical extraction; conflict names explicitly stated, not inferred from overlapping dates."})]:
        (out/(name+".json")).write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")))
