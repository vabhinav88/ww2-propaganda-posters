#!/usr/bin/env python3
"""Colour analysis of the 100 StoryMap posters (reads the originals from the sibling
folder 'WW2 Propaganda Posters', writes data/colors.csv and data/colors.json).

Per poster: each pixel of a 300 px copy is converted to HSV and sorted into nine named
buckets (red, orange, yellow, green, blue, purple, white, grey, black); pixels with
saturation under 0.28 count as neutral so aged paper is not read as orange. Also mean
saturation, mean brightness, the Hasler & Suesstrunk colourfulness score and a
five-colour k-means palette (hex codes, with the share of pixels each colour covers).
Per producer: a pooled six-colour palette over all its posters' pixels.
"""
import os, sys, csv, json, math, colorsys
import numpy as np
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), "WW2 Propaganda Posters")
codes = json.load(open(os.path.join(ROOT, "data/codes.json")))

def load(path, side=300):
    im = Image.open(path); im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((side, side)); return im

def kmeans(X, k=5, iters=25, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), k, replace=False)].astype(float)
    for _ in range(iters):
        lab = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            m = X[lab == j]
            if len(m): C[j] = m.mean(0)
    lab = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1).argmin(1)
    share = np.bincount(lab, minlength=k) / len(X); o = share.argsort()[::-1]
    return C[o].astype(int), share[o]

def classify(h, s, v):
    if v < 0.22: return "black"
    if s < 0.28 and v > 0.78: return "white"
    if s < 0.28: return "gray"
    if h < 0.04 or h >= 0.92: return "red"
    if h < 0.10: return "orange"
    if h < 0.19: return "yellow"
    if h < 0.45: return "green"
    if h < 0.72: return "blue"
    return "purple"

BUCKETS = ["red", "orange", "yellow", "green", "blue", "purple", "white", "gray", "black"]
rows = []; pixels_by_country = {}
for r in codes:
    folder = r["id"].split("_")[0]
    path = os.path.join(SRC, folder, r["file"])
    im = load(path)
    a = np.asarray(im).reshape(-1, 3).astype(float) / 255.0
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in a])
    names = [classify(*p) for p in hsv]; n = len(names)
    buckets = {b: names.count(b) / n for b in BUCKETS}
    rg = a[:, 0] - a[:, 1]; yb = 0.5 * (a[:, 0] + a[:, 1]) - a[:, 2]
    colorfulness = math.sqrt(rg.std() ** 2 + yb.std() ** 2) + 0.3 * math.sqrt(rg.mean() ** 2 + yb.mean() ** 2)
    pal, share = kmeans((a * 255).astype(int), 5)
    sat_pal = [colorsys.rgb_to_hsv(*(c / 255.0)) for c in pal]
    dom = max(range(5), key=lambda i: sat_pal[i][1] * share[i])
    rows.append(dict(id=r["id"], country=r["country"], bloc=r["bloc"], title=r["title"],
                     mean_sat=round(float(hsv[:, 1].mean()), 3), mean_val=round(float(hsv[:, 2].mean()), 3),
                     colorfulness=round(colorfulness, 3), dom_hue=round(sat_pal[dom][0], 3),
                     palette=["#%02x%02x%02x" % tuple(c) for c in pal], palette_share=[round(float(s), 3) for s in share],
                     **{f"share_{k}": round(v, 4) for k, v in buckets.items()}))
    small = np.asarray(load(path, 120)).reshape(-1, 3)
    pixels_by_country.setdefault(r["country"], []).append(small)
    print(r["id"], f"red={buckets['red']:.2f} black={buckets['black']:.2f} sat={hsv[:,1].mean():.2f}", rows[-1]["palette"])

country_pal = {}
for c, px in pixels_by_country.items():
    X = np.concatenate(px); X = X[np.random.default_rng(1).choice(len(X), min(20000, len(X)), replace=False)]
    pal, share = kmeans(X, 6, 20)
    country_pal[c] = [{"hex": "#%02x%02x%02x" % tuple(k), "share": round(float(s), 3)} for k, s in zip(pal, share)]

with open(os.path.join(ROOT, "data/colors.csv"), "w", newline="") as f:
    flat = [{**{k: v for k, v in r.items() if k not in ("palette", "palette_share")},
             "palette": " ".join(r["palette"]), "palette_share": " ".join(map(str, r["palette_share"]))} for r in rows]
    w = csv.DictWriter(f, list(flat[0].keys())); w.writeheader(); w.writerows(flat)
json.dump({"posters": rows, "country_palettes": country_pal}, open(os.path.join(ROOT, "data/colors.json"), "w"), indent=1)
print("done", len(rows))
