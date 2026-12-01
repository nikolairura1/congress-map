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
    for path in paths:
        if not re.search(r"\d_to_\d+\.geojson$",path.name): continue
        frame = gpd.read_file(path).to_crs("EPSG:4326")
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
    for congress, features in plans.items():
        from shapely.geometry import shape, mapping
        from shapely import make_valid, union_all
        grouped = defaultdict(list)
        for f in features:
            if f["geometry"]:
                grouped[f["properties"]["state"]].append(make_valid(shape(f["geometry"])))
        states = [{"type":"Feature","properties":{"state":s},"geometry":mapping(union_all(gs))} for s,gs in grouped.items()]
        house = [f for f in features if f["properties"]["district"] >= 0]
        for prefix, records in [("congress",house),("senate",states)]:
            (OUT/f"{prefix}-{congress}.json").write_text(json.dumps({"type":"FeatureCollection","features":records},separators=(",",":")))
    (OUT/"UCLA-LICENSE.txt").write_bytes((pathlib.Path(tmp)/"LICENSE").read_bytes())
    (OUT/"manifest.json").write_text(json.dumps({"congresses":sorted(plans),"features":{k:len(v) for k,v in plans.items()}},indent=2))
print("Prepared",len(plans),"Congresses")
