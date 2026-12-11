#!/usr/bin/env python3
"""Build a preview of the map on Melissa's base map v10 (data/masters/zip_master.csv)
into v10/, without touching the live pages John uses.

v10/ is a copy of iac_map.html, profile.html and files/neighborhood-map.html
with their data rebuilt from the ZIP master:
- files/service_centers.json: one entry per v10 Service Center with its ZIPs
  (existing scid kept when the name matches; new ones from 101 up);
- files/sc_locations.json and the SC_COORDS / SC_LOCATIONS constants;
- community_data.json: every v10 ZIP with scid, sc_name, community, anchor
  (all indicator fields of existing ZIPs kept);
- files/sc_classification.json: kept for matching SCs; new SCs show
  "classification pending".
"Unaligned / Floater" ZIPs are not given a Service Center.
"""
import csv, json, os, re, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(R, "v10")
norm = lambda s: re.sub(r"[\s\-–.]+", " ", s.replace(" Service Center", "")).strip().lower()
M = list(csv.DictReader(open(os.path.join(R, "data/masters/zip_master.csv"), encoding="utf-8")))
oldsc = json.load(open(os.path.join(R, "files/service_centers.json")))
oldloc = json.load(open(os.path.join(R, "files/sc_locations.json")))
oldcls = json.load(open(os.path.join(R, "files/sc_classification.json")))
cd = json.load(open(os.path.join(R, "community_data.json")))
byname = {norm(v["name"]): k for k, v in oldsc.items()}
def num(x):
    try: return int(float(x))
    except: return 0
groups = {}
for r in M:
    s = r["service_center"]
    if not s or s.startswith("Unaligned"): continue
    groups.setdefault(s, []).append(r)
nxt = 101; ids = {}
for s in sorted(groups):
    k = byname.get(norm(s))
    if not k: k = str(nxt); nxt += 1
    ids[s] = k
sc, loc, coords, cls = {}, {}, {}, {}
for s, rows in groups.items():
    k = ids[s]
    rows.sort(key=lambda r: -num(r["population"]))
    p10 = sum((cd.get(r["zip"], {}).get("pop_2010") or 0) for r in rows)
    p20 = sum((cd.get(r["zip"], {}).get("pop_2020") or 0) for r in rows)
    sc[k] = {"name": s + " Service Center",
             "zips": [{"zip": r["zip"], "town": r["town"], "state": r["state"], "population": num(r["population"]),
                       "landform": cd.get(r["zip"], {}).get("dominant_landform", ""), "community": r["community"]} for r in rows],
             "pop_2010": p10 or None, "pop_2020": p20 or None,
             "pct_change_2010_2020": round((p20 - p10) / p10, 5) if p10 else None,
             "anchor": rows[0]["anchor"]}
    if k in oldloc and any(r["zip"] == oldloc[k]["anchor_zip"] for r in rows):
        loc[k] = dict(oldloc[k], name=s + " Service Center")
    else:
        town = next((r for r in rows if norm(r["town"]) == norm(s.split("-")[0])), rows[0])
        loc[k] = {"name": s + " Service Center", "lat": float(town["lat"]), "lng": float(town["lng"]),
                  "anchor_zip": town["zip"], "anchor_town": town["town"]}
    coords[k] = {"lat": loc[k]["lat"], "lng": loc[k]["lng"]}
    if k in oldcls: cls[k] = dict(oldcls[k], zip_count=len(rows))
    else: cls[k] = {"name": s, "zip_count": len(rows)}
newcd = {}
for r in M:
    z = r["zip"]; s = r["service_center"]; k = ids.get(s, "")
    rec = dict(cd.get(z, {"zip": z, "town": r["town"], "state": r["state"], "county": r["county"],
                           "population": num(r["population"])}))
    rec.update({"scid": k, "sc_name": s, "community": r["community"], "anchor": r["anchor"]})
    newcd[z] = rec
os.makedirs(os.path.join(O, "files", "js"), exist_ok=True)
def dump(p, d): json.dump(d, open(os.path.join(O, p), "w", encoding="utf-8"), ensure_ascii=False)
dump("files/service_centers.json", sc); dump("files/sc_locations.json", loc)
dump("files/sc_classification.json", cls); dump("community_data.json", newcd)
# copy pages and assets, point shared assets back to the live site
for f in ["files/iac_boundaries.json", "files/iac_full_service_area.json", "files/LENS_LOGO_recolored.png",
          "iac_town_lookup_index.json", "files/js/iac-indicators.js"]:
    shutil.copy(os.path.join(R, f), os.path.join(O, f))
if os.path.exists(os.path.join(O, "files/indicators")): shutil.rmtree(os.path.join(O, "files/indicators"))
shutil.copytree(os.path.join(R, "files/indicators"), os.path.join(O, "files/indicators"))
banner = ('<div style="position:fixed;bottom:8px;left:8px;z-index:99999;background:#b45309;color:#fff;'
          'font:600 12px Arial;padding:5px 9px;border-radius:4px">PREVIEW: base map v10</div>')
def page(src, dst, repl):
    s = open(os.path.join(R, src), encoding="utf-8").read()
    for a, b in repl: s = re.sub(a, lambda m, b=b: b, s, count=1, flags=re.S)
    s = s.replace("</body>", banner + "</body>", 1)
    open(os.path.join(O, dst), "w", encoding="utf-8").write(s)
page("iac_map.html", "iac_map.html", [(r"const SC_LOCATIONS = \{.*?\};", "const SC_LOCATIONS = " + json.dumps(loc) + ";")])
page("files/neighborhood-map.html", "files/neighborhood-map.html", [(r"const SC_COORDS = \{.*?\};", "const SC_COORDS = " + json.dumps(coords) + ";")])
page("profile.html", "profile.html", [])
# links to pages not in the preview go back to the live site
for f in ["iac_map.html", "profile.html", "files/neighborhood-map.html"]:
    p = os.path.join(O, f); s = open(p, encoding="utf-8").read()
    up = "../" if f.startswith("files/") else ""
    for target in ["iac_home.html", "community-profile.html", "portal.html", "index.html", "lens.html"]:
        s = s.replace('"' + target, '"../' + up + target).replace("`" + target, "`../" + up + target).replace("'" + target, "'../" + up + target)
    open(p, "w", encoding="utf-8").write(s)
print(len(sc), "Service Centers,", len(newcd), "ZIPs; new scids:", {s: k for s, k in ids.items() if int(k) > 100})
