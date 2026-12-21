#!/usr/bin/env python3
"""Merge the hand-written codes (codes_source.py) with the slide sheet into data/codes.csv and data/codes.json."""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
from codes_source import C
SHEET = os.path.join(os.path.dirname(ROOT), "WW2 Propaganda Posters", "storymap_slides.csv")
slides = {r["Slide"]: r for r in csv.DictReader(open(SHEET, encoding="utf-8"))}
META = os.path.join(os.path.dirname(ROOT), "WW2 Propaganda Posters", "poster_metadata.csv")
meta = {r["File"]: r for r in csv.DictReader(open(META, encoding="utf-8-sig"))}
NAMES = {"US": "United States", "UK": "United Kingdom", "USSR": "Soviet Union", "Germany": "Germany", "Italy": "Italy", "Japan": "Japan"}
rows = []
for c in C:
    s = slides[c["id"]]
    cc = c["id"].split("_")[0]
    country = NAMES.get(cc, "Vichy France" if c["bloc"] == "Vichy France" else "Free France")
    rows.append(dict(id=c["id"], country=country, bloc=c["bloc"], title=s["Title"], date=s["Date"], artist=s["Artist"],
        place=s["Place"], file=s["File"], image="posters/" + c["id"] + ".jpg", commons_image=s["Image_URL"], credit=s["Credit"], licence=meta.get(s["File"], {}).get("License", ""), commons_page=meta.get(s["File"], {}).get("Commons page", ""),
        emotion=s["Emotion"], call_to_action=s["Call_to_action"], description=s["Description"],
        themes=c["themes"], enemy_named=c["enemy_named"], enemy_form=c["enemy_form"], dehumanization=c["dehumanization"],
        violence=c["violence"], atrocity_claim=c["atrocity_claim"], women_role=c["women_role"] or "none", women_agency=c["women_agency"] or "",
        slogan_original=c["slogan_original"], slogan_english=c["slogan_english"], poster_text_en=c["poster_text_en"], coder_note=c["note"]))
with open(os.path.join(ROOT, "data/codes.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
json.dump(rows, open(os.path.join(ROOT, "data/codes.json"), "w"), ensure_ascii=False, indent=1)
print("codes:", len(rows))
