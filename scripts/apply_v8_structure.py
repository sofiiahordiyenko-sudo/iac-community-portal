#!/usr/bin/env python3
"""Move the Indicator Master onto the 7 V8 components (John, 27 Nov 2026).

Reads data/indicators/v8_crosswalk.csv (Emem's crosswalk of our indicators to
V8 IDs, 26 Nov 2026, with Sofiia's corrections of 27 Nov) and:
- rewrites data/indicators/components.csv with the 7 V8 components;
- sets component_id of every indicator to the V8 component of its V8 ID
  (first digit), or to a fixed home where V8 has no row yet;
- fills the new column v8_indicator_id;
- renumbers priority_rank inside each component: indicators with data
  first (John: "under the components show whatever we have").
Run, then: python3 scripts/build_indicators.py
"""
import csv, io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "indicators")
COMPONENTS = [("culture", "Culture"), ("demographics", "Demographics"), ("economy", "Economy"),
              ("environment", "Environment"), ("governance", "Governance"),
              ("infrastructure", "Infrastructure"), ("services", "Services")]
BY_DIGIT = {str(i + 1): c[0] for i, c in enumerate(COMPONENTS)}
# Corrections agreed 27 Nov 2026 (email to Emem and John)
FIX = {"hhs_mental_health": "7030200.03", "inf_housing_cost_burden": "3010202.01",
       "edu_postsecondary_educational_attainment": "7010100.01"}
# No V8 row yet: home component (Emem to add them as Potential rows)
NO_V8 = {"saf_homicide_rate": "services", "con_regional_connectivity_market_access": "infrastructure",
         "ccq_social_connectedness": "culture", "ccq_sense_of_belonging_community_satisfaction": "culture",
         "pop_population_balance": "demographics", "pop_dominant_landform": "environment"}
STATUS_ORDER = {"published": 0, "defined": 1}


def main():
    cw = {r["indicator_id"]: r for r in csv.DictReader(open(os.path.join(D, "v8_crosswalk.csv"), encoding="utf-8"))}
    p = os.path.join(D, "indicator_master.csv")
    raw = open(p, encoding="utf-8", newline="").read()
    rd = csv.DictReader(io.StringIO(raw)); cols = list(rd.fieldnames); rows = list(rd)
    if "v8_indicator_id" not in cols:
        cols.insert(cols.index("component_id") + 1, "v8_indicator_id")
    by_id = {r["indicator_id"]: r for r in rows}
    for r in rows:
        if r["level"] != "indicator":
            continue
        iid = r["indicator_id"]
        v8 = FIX.get(iid) or (cw.get(iid, {}).get("v8_indicator_id") or "")
        r["v8_indicator_id"] = v8
        if v8:
            r["component_id"] = BY_DIGIT[v8[0]]
        elif iid in NO_V8:
            r["component_id"] = NO_V8[iid]
        else:
            raise SystemExit(f"{iid}: no V8 ID and no home component")
    for r in rows:  # measures follow their parent
        if r["level"] != "indicator":
            par = by_id[r["parent_indicator_id"]]
            r["component_id"] = par["component_id"]; r.setdefault("v8_indicator_id", "")
            r["v8_indicator_id"] = r.get("v8_indicator_id") or ""
    for cid, _ in COMPONENTS:
        inds = [r for r in rows if r["level"] == "indicator" and r["component_id"] == cid]
        inds.sort(key=lambda r: (STATUS_ORDER.get(r["status"], 2), int(r["priority_rank"] or 99), r["indicator_id"]))
        for n, r in enumerate(inds, 1):
            r["priority_rank"] = str(n)
    out = io.StringIO(); w = csv.DictWriter(out, cols, lineterminator="\r\n"); w.writeheader(); w.writerows(rows)
    open(p, "w", encoding="utf-8", newline="").write(out.getvalue())
    with open(os.path.join(D, "components.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["component_id", "component_name", "display_order", "in_top10_structure", "weight", "notes"])
        for i, (cid, name) in enumerate(COMPONENTS, 1):
            w.writerow([cid, name, i, "yes", "", f"V8 component {i} (Emem's Indicator ID, first digit)"])
    for cid, name in COMPONENTS:
        inds = [r for r in rows if r["level"] == "indicator" and r["component_id"] == cid]
        print(f"{name:15s} {len(inds):2d} indicators, {sum(1 for r in inds if r['status']=='published')} with data")


if __name__ == "__main__":
    main()
