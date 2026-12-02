"""Local birthplace index and independently sourced demographic roster import."""
import json,re,unicodedata,urllib.request,pathlib
from html.parser import HTMLParser
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCES={
 "Black / African American":"https://history.house.gov/Exhibitions-and-Publications/BAIC/Historical-Data/Black-American-Representatives-and-Senators-by-Congress/",
 "Hispanic / Latino":"https://history.house.gov/Exhibitions-and-Publications/HAIC/Historical-Data/Hispanic-American-Representatives,-Senators,-Delegates,-and-Resident-Commissioners-by-Congress/",
 "Asian / Pacific Islander American":"https://history.house.gov/Exhibitions-and-Publications/APA/Historical-Data/By-Congress/",
 "American Indian / Alaska Native":"https://www.senate.gov/senators/american-indian-senators.htm"
}
NAMES="Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia|Puerto Rico|Guam|American Samoa|Virgin Islands|Northern Mariana Islands".split("|")
CODES="AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR GU AS VI MP".split()
ABBR="Ala|Alaska|Ariz|Ark|Calif|Colo|Conn|Del|Fla|Ga|Hawaii|Idaho|Ill|Ind|Iowa|Kans|Ky|La|Maine|Md|Mass|Mich|Minn|Miss|Mo|Mont|Nebr|Nev|N H|N J|N Mex|N Y|N C|N Dak|Ohio|Okla|Oreg|Pa|R I|S C|S Dak|Tenn|Tex|Utah|Vt|Va|Wash|W Va|Wis|Wyo|D C|P R|Guam|American Samoa|Virgin Islands|Northern Mariana Islands".split("|")
def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()))
STATE={norm(n):c for n,c in zip(NAMES,CODES)}
STATE.update({norm(n):c for n,c in zip(ABBR,CODES)})
STATE.update({norm(c):c for c in CODES})
STATE.update({"kan":"KS","neb":"NE","ore":"OR","nmex":"NM","n dak":"ND","s dak":"SD","w virg":"WV","dakota territory":None,"washington dc":"DC"})
FOREIGN=set("England|Scotland|Wales|Ireland|Northern Ireland|United Kingdom|Canada|Mexico|Germany|France|Italy|Spain|Portugal|Poland|Russia|Ukraine|China|Japan|India|Pakistan|Philippines|Cuba|Jamaica|Haiti|Dominican Republic|Panama|Colombia|Peru|Argentina|Brazil|Austria|Hungary|Switzerland|Sweden|Norway|Denmark|Finland|Netherlands|Belgium|Greece|Turkey|Iran|Iraq|Israel|Lebanon|Syria|Egypt|Somalia|Nigeria|Ethiopia|South Africa|Australia|New Zealand|Taiwan|South Korea|Vietnam|Czechoslovakia|Prussia|British West Indies|West Indies|British Honduras|Ceylon|Soviet Union".lower().split("|"))
def birthplace(bio,id):
    # Bioguide typically starts "SURNAME, Given ...; born in City, State, date;"
    m=re.search(r"\bborn\s+(?:in|at|near|on)\s+([^;]{2,220})",bio or "",re.I)
    if not m:return None
    loc=re.split(r",?\s+(?:on\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December|circa|about|\d{4}\b)",m[1],maxsplit=1,flags=re.I)[0].strip(" ,.")
    loc=re.sub(r"^(?:a farm near|a farm in|the vicinity of)\s+","",loc,flags=re.I)
    parts=[norm(x) for x in loc.split(",") if x.strip()]
    if not parts:return None
    key=parts[-1]
    key=re.sub(r" (?:territory|colony)$","",key)
    state=STATE.get(key)
    if not state and len(parts)==1:
        for name in sorted(STATE,key=len,reverse=True):
            if len(name)>2 and key.endswith(" "+name):
                state=STATE[name];break
    foreign=key in FOREIGN or any(key.endswith(" "+n) for n in FOREIGN)
    if state and foreign:return None
    return {"place":loc,"state":state,"foreign":bool(foreign),"source":"https://bioguide.congress.gov/search/bio/"+id} if state or foreign else {"place":loc,"state":None,"foreign":False,"source":"https://bioguide.congress.gov/search/bio/"+id}

class Table(HTMLParser):
    def __init__(self):super().__init__();self.rows=[];self.row=None;self.cell=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=[];self.links=[]
        elif tag in ("td","th") and self.row is not None:self.cell=[]
        elif tag=="a" and self.row is not None:self.links.append(dict(attrs).get("href",""))
    def handle_data(self,d):
        if self.cell is not None:self.cell.append(d)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None:self.row.append(" ".join("".join(self.cell).split()));self.cell=None
        elif tag=="tr" and self.row is not None:self.rows.append((self.row,self.links));self.row=None

def import_demographics(expected,cache,refresh=False):
    path=cache/"demographic-rosters.json"
    old=json.loads(path.read_text()) if path.exists() else {}
    if old and not refresh:return old
    by_house={str(m["id"].get("house_history")):id for id,m in expected.items() if m["id"].get("house_history")}
    by_last=defaultdict(list)
    for id,m in expected.items():by_last[norm(m["name"]["last"])].append((id,m))
    result={}
    for group,url in SOURCES.items():
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"CongressAtlas/1.0 (https://github.com/nikolairura1/congress-map)"})
            with urllib.request.urlopen(req,timeout=25) as f:raw=f.read().decode("utf-8","replace")
            parser=Table();parser.feed(raw);matched={};unmatched=[]
            for cells,links in parser.rows:
                if group=="American Indian / Alaska Native":
                    # Senate roster only; match names exactly where possible.
                    if len(cells)<2:continue
                    name=cells[0]
                    if not any(re.search(r"\b\d{4}\b",v) for v in cells[1:]):continue
                    state=None;cong=None
                else:
                    if len(cells)<5 or not re.match(r"^\d+(?:st|nd|rd|th)\b",cells[0],re.I):continue
                    cong=int(re.match(r"\d+",cells[0])[0]);name=cells[1];state=cells[2].strip()
                id=None
                for link in links:
                    hit=re.search(r"\b[A-Z]\d{6}\b",link)
                    if hit and hit[0] in expected:id=hit[0];break
                    hit=re.search(r"/People/Detail/(\d+)",link,re.I)
                    if hit and hit[1] in by_house:id=by_house[hit[1]];break
                if not id:
                    clean=re.sub(r"\s+\d+\s*$","",name).strip()
                    if "," in clean:last,first=clean.split(",",1)
                    else:
                        bits=clean.split()
                        if len(bits)<2:continue
                        last,first=bits[-1]," ".join(bits[:-1])
                    tokens=set(norm(first).split())
                    hits=[]
                    for mid,m in by_last[norm(last)]:
                        n=m["name"]; given=set(norm(n.get("first","")+" "+n.get("nickname","")).split())
                        if not given&tokens:continue
                        if state and not any(t["state"]==state and (not cong or int(t["start"][:4])<=1789+2*(cong-1)+2 and int(t["end"][:4])>=1789+2*(cong-1)) for t in m["terms"]):continue
                        hits.append(mid)
                    if len(hits)==1:id=hits[0]
                if id:matched[id]={"group":group,"source":url}
                else:unmatched.append(name)
            if not matched:raise ValueError("No roster matches")
            result[group]={"members":matched,"unmatched":sorted(set(unmatched)),"source":url}
            print("Demographic roster",group,len(matched),"unmatched",len(set(unmatched)),flush=True)
        except Exception as exc:
            print("Demographic roster unavailable",group,exc,flush=True)
            if group in old:result[group]=old[group]
    cache.mkdir(parents=True,exist_ok=True)
    if result:path.write_text(json.dumps(result,ensure_ascii=False))
    return result

def build_people(bios,expected,out,cache,refresh=False):
    demographics=import_demographics(expected,cache,refresh)
    rows={}
    for id,m in expected.items():
        b=birthplace(bios.get(id,""),id)
        groups=[d["members"][id] for d in demographics.values() if id in d["members"]]
        rows[id]={"birthplace":b,"demographics":groups}
    assert birthplace("born in San Antonio, Tex., January 1, 1950;","test")["state"]=="TX"
    assert birthplace("born in Dublin, Ireland, March 1, 1800;","test")["foreign"]
    assert birthplace("born in Boston, Mass., 1800;","test")["state"]=="MA"
    assert birthplace("born in an unknown place;","test")["state"] is None
    (out/"people-members.json").write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")))
    (out/"people-audit.json").write_text(json.dumps({"birthplace_classified":sum(bool(r["birthplace"] and (r["birthplace"]["state"] or r["birthplace"]["foreign"])) for r in rows.values()),"demographic_counts":dict(Counter(g["group"] for r in rows.values() for g in r["demographics"])),"rosters":{k:{"source":v["source"],"unmatched":v["unmatched"]} for k,v in demographics.items()}},indent=2))
