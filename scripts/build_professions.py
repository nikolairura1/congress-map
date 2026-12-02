"""Extract documented legal and physician careers, independently of education."""
import json,re
from collections import Counter

PATTERNS={
 "Lawyers": re.compile(r"\b(?:admitted to (?:the |practice of law|practice before the )?(?:(?:[A-Z][a-z]+ )?bar|practice law)|(?:began|commenced|resumed|engaged in|entered|returned to) (?:the )?(?:practice of law|law practice|legal practice)|practi[cs](?:ed|ing|es) law|(?:a |an |as |was |became |is |worked as |served as )(?:(?:trial|civil rights|criminal defense|corporate|private practice|prosecuting|district|state|county|city|assistant|deputy|United States|U\.S\.) )*(?:lawyer|attorney|prosecutor|public defender|solicitor|barrister)\b|(?:district|county|city|state|United States|U\.S\.) attorney\b|attorney general\b|(?:lawyer|attorney|prosecutor|public defender|barrister)(?=\s*[,;:]|\s*$)|law partner\b|partner (?:in|at) (?:a |the )?law firm|(?:judge|justice) of (?:the )?[^;]{0,60}\bcourt\b)",re.I),
 "Physicians": re.compile(r"\b(?:practi[cs](?:ed|ing|es) medicine|(?:began|commenced|resumed|engaged in|entered|returned to) (?:the )?(?:practice of medicine|medical practice)|(?:a |an |as |was |became |is |worked as |served as )(?:(?:medical|military|army|navy|flight|general|family|emergency|orthopedic|orthopaedic|cardiac|thoracic|vascular|neurological|plastic|trauma|pediatric) )*(?:physician|surgeon|medical doctor|internist|cardiologist|pediatrician|psychiatrist|anesthesiologist|radiologist|neurologist|ophthalmologist|dermatologist|obstetrician|gynecologist|oncologist|urologist|neurosurgeon|pathologist|family practitioner)\b|(?:physician|surgeon|medical doctor|internist|cardiologist|pediatrician|psychiatrist|anesthesiologist|radiologist|neurologist|ophthalmologist|dermatologist|obstetrician|gynecologist|oncologist|urologist|neurosurgeon|pathologist)(?=\s*[,;:]|\s*$)|(?:medical|surgical) residency\b|(?:army|navy|military|flight) surgeon\b)",re.I)
}
RELATIVE=re.compile(r"\b(?:father|mother|husband|wife|son|daughter|brother|sister|grandfather|grandmother)\b.{0,35}\b(?:was|is|worked as|served as|became)\b",re.I)
EXCLUDE=re.compile(r"\b(?:aspiring|wanted to become|studied to become|never practiced|never practised|did not practice|did not practise|assistant to|secretary to|law clerk to|legal assistant to)\b",re.I)
def parse_professions(bio,source,first_term=None):
    out=[]
    for clause in re.split(r";|\n",bio or ""):
        clause=" ".join(clause.split())
        if not clause or RELATIVE.search(clause) or EXCLUDE.search(clause):continue
        for kind,pattern in PATTERNS.items():
            match=pattern.search(clause)
            if not match:continue
            # Ignore non-physician doctorates, dentists and veterinary careers.
            if kind=="Physicians" and re.search(r"\b(?:veterinary|veterinarian|dental|dentist|oral surgeon|podiatr(?:ist|y)|chiropract(?:or|ic))\b",clause,re.I):continue
            # A year immediately following an occupation or admission event is usable;
            # do not use birth years or arbitrary years elsewhere in the biography.
            tail=clause[match.end():match.end()+100]
            year=re.match(r"[\s,]*(?:in\s+|from\s+)?((?:17|18|19|20)\d{2})\b",tail,re.I)
            if not year:
                year=re.search(r"\bin ((?:17|18|19|20)\d{2})\b",tail,re.I)
            row={"profession":kind,"evidence":clause,"source":source}
            if year:row["year"]=int(year[1])
            # Biographical Directory is chronological in general, but not invariably.
            # Only mark a pre-Congress date when the evidence itself establishes it.
            if not year and re.search(r"\b(?:prior to|before) (?:his |her |their )?(?:election|entering congress|congressional service)\b",clause,re.I) and first_term:
                row["documented_by"]=first_term
            if row not in out:out.append(row)
    return out

def build_professions(bios,expected,out,directory):
    rows={}; counts=Counter()
    for id,m in expected.items():
        first=min((t.get("legal_start") or t["start"] for t in m.get("terms",[])),default=None)
        items=parse_professions(bios.get(id,""),"https://bioguide.congress.gov/search/bio/"+id,first)
        items+=parse_professions(directory.get(id,""),"https://www.govinfo.gov/content/pkg/CDIR-2026-02-20/text/CDIR-2026-02-20.txt",first)
        rows[id]=items
        for p in {r["profession"] for r in items}:counts[p]+=1
    assert parse_professions("studied law; was admitted to the bar in 1836 and commenced practice","test")[0]["profession"]=="Lawyers"
    assert parse_professions("physician; practiced medicine in Ohio","test")[0]["profession"]=="Physicians"
    assert not parse_professions("graduated from law school in 1990; graduated from medical school in 1995","test")
    assert not parse_professions("father was a physician; dental surgeon; never practiced law","test")
    assert counts["Lawyers"]>100 and counts["Physicians"]>10,counts
    (out/"profession-members.json").write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")))
    (out/"profession-audit.json").write_text(json.dumps({"counts":dict(counts),"members":len(rows),"method":"Explicit occupational or professional qualification evidence; academic degrees alone excluded."},indent=2))
    print("Professional affiliations:",dict(counts),flush=True)
