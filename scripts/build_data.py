"""Prepare static congressional boundaries. Run from repository root."""
import json, pathlib, subprocess, tempfile, re
from collections import defaultdict
import geopandas as gpd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)
SOURCE = "https://github.com/JeffreyBLewis/congressional-district-boundaries.git"
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["git","clone","--depth","1",SOURCE,tmp],check=True)
    plans = defaultdict(list)
    paths = sorted((pathlib.Path(tmp)/"GeoJson").glob("*.geojson"))
    print("Reading",len(paths),"source files",flush=True)
    for i,path in enumerate(paths):
        if i%20==0: print("Import",i,"/",len(paths),path.name,flush=True)
        if not re.search(r"\d_to_\d+\.geojson$",path.name): continue
        frame = gpd.read_file(path).to_crs("EPSG:4326")
        # Bound geometric complexity before serialization and state unions.
        frame.geometry = frame.geometry.simplify(0.002, preserve_topology=True)
        # Retain only the fields used by the atlas before JSON serialization.
        # Source metadata includes pandas Timestamp values.
        frame = frame.rename(columns={k:k.lower() for k in frame.columns if k != frame.geometry.name})
        frame = frame[["startcong","endcong","statename","district",frame.geometry.name]]
        for feature in json.loads(frame.to_json(drop_id=True))["features"]:
            p = {k.lower():v for k,v in feature["properties"].items()}
            start,end = int(p["startcong"]),int(p["endcong"])
            state = p.get("statename")
            district = int(p["district"])
            if not state: continue
            feature["properties"] = {"state":state,"district":district}
            for congress in range(start,end+1):
                plans[congress].append(feature)
    missing = set(range(1,120))-set(plans)
    if missing: raise ValueError(f"Missing congresses: {sorted(missing)}")
    from shapely.geometry import shape, mapping, Polygon
    from shapely import make_valid, union_all
    def polygons(g):
        if g.geom_type=="Polygon": return [g]
        if hasattr(g,"geoms"): return [p for part in g.geoms for p in polygons(part)]
        return []
    def dissolve(gs):
        # Work on simplified, precision-snapped polygons, not raw census vertices.
        g=union_all([p for x in gs for p in polygons(x if x.is_valid else x.buffer(0))],grid_size=0.001)
        # Close narrow cracks in the historical source, then discard tiny
        # interior sliver holes. Retain substantive lakes and islands.
        g=g.buffer(0.003,quad_segs=1).buffer(-0.003,quad_segs=1)
        g=union_all([Polygon(p.exterior,[h for h in p.interiors if Polygon(h).area>0.001]) for p in polygons(g)],grid_size=0.001)
        return g.simplify(0.002,preserve_topology=True)
    names="Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia|Puerto Rico|Guam|American Samoa|Virgin Islands|Northern Mariana Islands".split("|")
    codes="AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR GU AS VI MP".split()
    code_to_name=dict(zip(codes,names))
    name_to_code={n.lower():s for s,n in code_to_name.items()}
    def code(n): return name_to_code.get(n.lower(),n.upper())
    terms=defaultdict(list)
    for file in ("legislators-historical.json","legislators-current.json"):
        for m in json.loads((OUT/file).read_text()):
            for t in m["terms"]:
                for c in range(1,120):
                    begin=f"{1789+2*(c-1)}-03-04" if c<74 else f"{1935+2*(c-74)}-01-03"
                    end=f"{1789+2*c}-03-04" if c<73 else f"{1935+2*(c-73)}-01-03"
                    if t["start"]<end and t["end"]>begin:
                        terms[c,t["state"],t["type"]].append(t)
    print("Membership indexed; building state outlines",flush=True)
    state_cache={}
    raw_groups={}
    dissolved_cache={}
    simplified_cache={}
    for congress,features in sorted(plans.items()):
        print("State outlines: Congress",congress,"cached plans",len(dissolved_cache),flush=True)
        grouped=defaultdict(list)
        for f in features:
            if f["geometry"]: grouped[code(f["properties"]["state"])].append(f)
        for s,gs in grouped.items():
            key=tuple(sorted(id(f) for f in gs))
            if key not in dissolved_cache:
                dissolved_cache[key]=dissolve([shape(f["geometry"]) for f in gs])
            state_cache[congress,s]=dissolved_cache[key]
        raw_groups[congress]=grouped
    repairs=[]
    unmatched=[]
    for congress,features in sorted(plans.items()):
        print("Writing Congress",congress,flush=True)
        grouped=raw_groups[congress]
        expected={s for c,s,ch in terms if c==congress and ch=="sen"}
        expected|={s for c,s,ch in terms if c==congress and ch=="rep"}
        states=[]
        house=[]
        by_state=defaultdict(list)
        for f in features:
            if f["properties"]["district"]>=0 and f["geometry"]:
                by_state[code(f["properties"]["state"])].append(f)
        for s in sorted(set(grouped)|expected):
            name=code_to_name.get(s,s)
            geom=state_cache.get((congress,s))
            if geom is None:
                # Borrow closest historical outline only if a state has
                # documented representation but no geography in this Congress.
                candidates=[c for c,st in state_cache if st==s]
                if not candidates:
                    unmatched.append({"congress":congress,"state":s,"reason":"no state outline"})
                    continue
                neighbor=min(candidates,key=lambda c:(abs(c-congress),c))
                geom=state_cache[neighbor,s]
                repairs.append({"congress":congress,"state":s,"outline_from":neighbor})
            prop={"state":name}
            if s in expected or s in grouped:
                states.append({"type":"Feature","properties":prop,"geometry":mapping(geom)})
            roster=terms.get((congress,s,"rep"),[])
            ds={t.get("district") for t in roster}
            existing=by_state[s]
            # Congress Legislators documents 0 as at-large; -1 is unknown,
            # never interpret unknown alone as statewide.
            statewide=bool(ds) and ds=={0}
            if ds=={1} and len({f["properties"]["district"] for f in existing})<=1:
                statewide=True
            if (congress,s)==(88,"AL"): statewide=True
            if statewide:
                house.append({"type":"Feature","properties":{"state":name,"district":0,"statewide":True},"geometry":mapping(geom)})
                if not existing or any(f["properties"]["district"]!=0 for f in existing):
                    repairs.append({"congress":congress,"state":s,"reason":"statewide constituency reconstructed"})
            else:
                numbered=[f for f in existing if f["properties"]["district"]!=0]
                for f in existing:
                    # A statewide seat alongside numbered seats is shown in
                    # each district's roster, not as an overlapping polygon.
                    if f["properties"]["district"]==0 and numbered: continue
                    k=id(f)
                    if k not in simplified_cache:
                        simplified_cache[k]={"type":"Feature","properties":dict(f["properties"]),"geometry":f["geometry"]}
                    house.append(simplified_cache[k])
                if not existing and roster:
                    unmatched.append({"congress":congress,"state":s,"districts":sorted(str(d) for d in ds),"reason":"missing numbered geometry"})
        for prefix,records in [("congress",house),("senate",states)]:
            (OUT/f"{prefix}-{congress}.json").write_text(json.dumps({"type":"FeatureCollection","features":records},separators=(",",":")))
        if congress==88:
            assert any(f["properties"]["state"]=="Alabama" and f["properties"]["district"]==0 for f in house)
            assert any(f["properties"]["state"]=="Alabama" for f in states)
    (OUT/"geometry-audit.json").write_text(json.dumps({"repairs":repairs,"unresolved":unmatched},indent=2))
    print("Geometry repairs",len(repairs),"unresolved",len(unmatched),flush=True)
    (OUT/"UCLA-LICENSE.txt").write_bytes((pathlib.Path(tmp)/"LICENSE").read_bytes())
    (OUT/"manifest.json").write_text(json.dumps({"congresses":sorted(plans),"features":{k:len(v) for k,v in plans.items()}},indent=2))
print("Prepared",len(plans),"Congresses")
