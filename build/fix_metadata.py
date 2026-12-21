#!/usr/bin/env python3
"""Corrections to titles, dates, artists and descriptions after an attribution audit (Dec 2026).
Applies to the slide sheet (../WW2 Propaganda Posters/storymap_slides.csv) and to data/storymap_export.json."""
import csv, json, html, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(os.path.dirname(ROOT), "WW2 Propaganda Posters", "storymap_slides.csv")
EXPORT = os.path.join(ROOT, "data", "storymap_export.json")

FIX = {
 "US_02": dict(Artist="Barbara J. Marks", Date="1943",
   Description="Barbara J. Marks's 1943 poster for the Office of War Information shows a Nazi-sleeved arm driving a dagger through a Bible, with a swastika armband and a blood-red ground. It shares its title with the 1942 Museum of Modern Art competition winner by Karl Koehler and Victor Ancona, with which it is often confused, and it defines the enemy as the destroyer of religion rather than as a soldier. The composition is stark: one arm, one blade, one book."),
 "US_03": dict(Artist="Jack Campbell, for Douglas Aircraft", Date="circa 1942–1943"),
 "US_04": dict(Date="1943"),
 "US_05": dict(Artist="Bernard Perlin", Date="1942"),
 "US_08": dict(Artist="Jack Campbell, for Douglas Aircraft", Date="circa 1942"),
 "US_09": dict(Artist="Unknown", Date="1944"),
 "US_10": dict(Artist="Ben Shahn", Date="1942"),
 "US_11": dict(Artist="Hotchkiss, for the U.S. Navy Industrial Incentive Division"),
 "US_12": dict(Artist="Unknown (Office of War Information)"),
 "US_13": dict(Artist="Unknown"), "US_07": dict(Artist="Unknown"),
 "US_14": dict(Title="Don't Be a Hitler: Keep the Plant Clean!", Artist="Unknown"),
 "US_15": dict(Artist="Unknown (U.S. Army Official Poster)"),
 "UK_02": dict(Artist="Unknown (signed 'Reeves')"),
 "UK_04": dict(Artist="Abram Games", Date="1942"),
 "UK_09": dict(Artist="Unknown (Ministry of Information)", Date="1940"),
 "UK_10": dict(Artist="Unknown (Ministry of Information)", Date="1940"),
 "UK_12": dict(Title="Greetings to the Heroic Warriors of the Soviet Union", Artist="Unknown", Date="1941–1942"),
 "UK_13": dict(Title="[Hands strangling the Nazi eagle]", Artist="Unknown"),
 "UK_14": dict(Artist="Unknown", Date="1944"),
 "UK_15": dict(Artist="Unknown (H.M. Stationery Office)"),
 "USSR_04": dict(Artist="Emmanuil Landres"),
 "USSR_05": dict(Artist="Aleksei Sittaro"),
 "USSR_06": dict(Artist="TASS Windows studio (artist not recorded)", Date="1943"),
 "USSR_07": dict(Artist="A. Aivazian (TASS Windows)", Date="1942"),
 "USSR_08": dict(Artist="A. Aivazian (TASS Windows)", Date="1942"),
 "USSR_09": dict(Artist="Kukryniksy (TASS Windows)"),
 "USSR_10": dict(Artist="Kukryniksy (TASS Windows)", Date="1943"),
 "USSR_12": dict(Artist="Unknown"),
 "USSR_15": dict(Artist="TASS Windows studio"),
 "Germany_04": dict(Artist="Unknown"),
 "Germany_07": dict(Artist="Unknown"),
 "Germany_09": dict(Artist="Rothgaengel (engraver)"),
 "Germany_11": dict(Artist="Unknown", Date="1940", Credit="Photograph of the poster, Wikimedia Commons"),
 "Germany_13": dict(Artist="G. Peiler"),
 "Germany_15": dict(Artist="German occupation authorities in Greece"),
 "Italy_01": dict(Title="[Jewish Bolshevik before the Statue of Liberty]", Artist="Gino Boccasile"),
 "Italy_02": dict(Title="[American soldier looting a church]", Artist="Gino Boccasile"),
 "Italy_03": dict(Artist="Gino Boccasile"), "Italy_04": dict(Artist="Gino Boccasile", Date="1943–1945"),
 "Italy_05": dict(Artist="Gino Boccasile"), "Italy_06": dict(Artist="Gino Boccasile", Date="circa 1940–1941"),
 "Italy_07": dict(Artist="Gino Boccasile"), "Italy_08": dict(Artist="Gino Boccasile"),
 "Italy_09": dict(Artist="Gino Boccasile", Date="1943–1945"), "Italy_10": dict(Artist="Gino Boccasile"),
 "Italy_11": dict(Artist="Gino Boccasile"), "Italy_12": dict(Artist="Gino Boccasile"), "Italy_14": dict(Artist="Gino Boccasile"),
 "Japan_04": dict(Title="[Roosevelt caricature] Manga cover, August 1943", Artist="Unknown", Date="August 1943"),
 "Japan_05": dict(Artist="Japanese occupation authorities, Java", Date="circa 1942–1945"),
 "Japan_06": dict(Artist="Unknown (Japanese occupation authorities, Java)"),
 "Japan_07": dict(Artist="Unknown", Date="circa 1940"),
 "Japan_08": dict(Title="[Ogre unmasking Roosevelt] Manga cover, October 1944", Artist="Yoshikuni Saso", Date="October 1944"),
 "Japan_09": dict(Artist="Unknown", Date="circa 1942–1945"),
 "Japan_03": dict(Date="August 1940"),
 "France_01": dict(Artist="Unknown (German propaganda services in France)", Date="February 1944"),
 "France_02": dict(Artist="Philippe Henri Noyer"),
 "France_03": dict(Artist="Unknown", Date="1944"),
 "France_06": dict(Artist="Unknown (Légion des volontaires français)"),
 "France_11": dict(Title="[Soviet soldier over a mass grave]", Artist="Unknown"),
 "France_13": dict(Artist="Charles de Gaulle (text)", Date="1940 (this copy printed 1944–1945)"),
 "France_14": dict(Artist="Unknown"), "France_15": dict(Artist="Unknown"),
}

rows = list(csv.DictReader(open(SHEET, encoding="utf-8")))
fields = list(rows[0].keys())
changed = {}
for r in rows:
    f = FIX.get(r["Slide"])
    if not f: continue
    old = dict(r)
    for k, v in f.items(): r[k] = v
    changed[r["Slide"]] = (old, r)
with open(SHEET, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)

def caption(r):
    c = r["Title"]
    if r["Date"]: c += f" ({r['Date']})"
    if r["Artist"]: c += f", {r['Artist']}"
    return c

D = json.load(open(EXPORT))
slides = D["storymap"]["slides"]
ov = slides[0]
ov["text"]["headline"] = "World War II Propaganda Posters, 1938–1945"
ov["text"]["text"] = ov["text"]["text"].replace("One hundred posters from seven poster cultures: the United States, the United Kingdom and the Soviet Union; Nazi Germany, Fascist Italy and Imperial Japan; and France divided between Vichy and the Free French.",
    "One hundred posters from eight producers: the United States, the United Kingdom and the Soviet Union; Nazi Germany, Fascist Italy and Imperial Japan; and France divided between Vichy and the Free French.")
by_title = {}
for s in slides[1:]: by_title.setdefault(s["text"]["headline"], s)
n = 0
for sid, (old, r) in changed.items():
    s = by_title[old["Title"]]
    s["text"]["headline"] = r["Title"]
    s["media"]["caption"] = caption(r)
    if "Credit" in FIX[sid]: s["media"]["credit"] = r["Credit"]
    t = s["text"]["text"]
    m = re.match(r"<p><em>([^·<]+)·", t)
    country = m.group(1).strip()
    meta = f"{country} · {r['Place']}" + (f" · {r['Date']}" if r["Date"] else "")
    t = re.sub(r"<p><em>.*?</em></p>", f"<p><em>{html.escape(meta)}</em></p>", t, count=1)
    if "Description" in FIX[sid]:
        t = re.sub(r"(<p><strong>Description:</strong> ).*?(</p>)", lambda mm: mm.group(1) + html.escape(r["Description"]) + mm.group(2), t, count=1)
    s["text"]["text"] = t; n += 1
json.dump(D, open(EXPORT, "w"), ensure_ascii=False, indent=1)
print("sheet rows changed:", len(changed), "slides patched:", n)
