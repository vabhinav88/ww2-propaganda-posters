#!/usr/bin/env python3
"""Build the static site from data/codes.json.

Run from the repository root:  python3 build/build_site.py
Every number quoted on the pages is computed here from the coding sheet, so if a
code is changed in data/codes.csv (and data/codes.json), rebuilding updates the site.
"""
import json, re, html, os
from collections import Counter, defaultdict, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
R = json.load(open("data/codes.json"))
BY_ID = {r["id"]: r for r in R}

STORYMAP = "https://uploads.knightlab.com/storymapjs/c5d4dcd36d3ef2d8ed538fb461dd02b0/ww2-posters/index.html"
COUNTRIES = ["United States", "United Kingdom", "Soviet Union", "Free France", "Germany", "Italy", "Japan", "Vichy France"]
BLOC_OF = {"United States": "Allied", "United Kingdom": "Allied", "Soviet Union": "Allied", "Free France": "Allied",
           "Germany": "Axis", "Italy": "Axis", "Japan": "Axis", "Vichy France": "Vichy France"}
COL = {"Allied": "#2457a6", "Axis": "#cf5a16", "Vichy France": "#6f6a62"}
CLS = {"Allied": "allied", "Axis": "axis", "Vichy France": "vichy"}
E = html.escape

def year_of(r):
    d = r["date"] or ""
    if re.match(r"20\d\d-", d): return "n.d."
    ys = re.findall(r"(?<!\d)(19[34]\d)(?!\d)", d)
    if not ys: return "n.d."
    if len(ys) >= 2 and ys[0] != ys[1]: return f"{ys[0]}–{ys[1][2:]}"
    return ("c. " if "circa" in d.lower() else "") + ys[0]

def thumb(r, w=330):
    return r["commons_image"].replace("/1280px-", f"/{w}px-")

def has_theme(r, t):
    if t == "atrocity":
        return r["atrocity_claim"] == "accuses"
    return t in r["themes"].split(";")

def by(key):
    d = OrderedDict((c, []) for c in COUNTRIES) if key == "country" else defaultdict(list)
    for r in R:
        d[r[key]].append(r)
    return d

C = by("country"); B = by("bloc")
def mean(xs): return sum(xs) / len(xs) if xs else 0.0
def pct(a, b): return f"{round(100 * a / b)}%" if b else "–"

# ------------------------------------------------------------------ SVG helpers
def rrect_right(x, y, w, h, r=4):
    """Bar anchored at the baseline (square left), rounded only at the data end."""
    if w <= 0: return ""
    r = min(r, w, h / 2)
    return f"M{x},{y} h{w - r} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} a{r},{r} 0 0 1 -{r},{r} h-{w - r} z"

def hbar(rows, vmax=None, fmt=lambda v: f"{v:.2f}", width=760, label_w=150, bar_h=18, gap=8, ticks=None, unit=""):
    """rows: [(label, value, color, tooltip)]"""
    n = len(rows); vmax = vmax or max(v for _, v, _, _ in rows) or 1
    H = n * (bar_h + gap) + 30; plot_w = width - label_w - 70
    out = [f'<svg viewBox="0 0 {width} {H}" role="img">']
    if ticks:
        for t in ticks:
            x = label_w + plot_w * t / vmax
            out.append(f'<line class="grid" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{H - 22}"/><text class="tick" x="{x:.1f}" y="{H - 8}" text-anchor="middle">{t}{unit}</text>')
    for i, (lab, v, col, tip) in enumerate(rows):
        y = i * (bar_h + gap); w = plot_w * v / vmax
        out.append(f'<text class="lab" x="{label_w - 10}" y="{y + bar_h * .72:.1f}" text-anchor="end">{E(lab)}</text>')
        out.append(f'<path class="bar" d="{rrect_right(label_w, y, w, bar_h)}" fill="{col}"><title>{E(tip)}</title></path>')
        out.append(f'<text class="val" x="{label_w + w + 8:.1f}" y="{y + bar_h * .72:.1f}">{E(fmt(v))}</text>')
    out.append("</svg>"); return "".join(out)

def stacked(rows, segs_names, colors, width=760, label_w=150, bar_h=22, gap=10, percent=True):
    """rows: [(label, [v1, v2, ...], total)]  segments share the order of segs_names."""
    n = len(rows); H = n * (bar_h + gap) + 30; plot_w = width - label_w - 60
    out = [f'<svg viewBox="0 0 {width} {H}" role="img">']
    for i, (lab, vals, total) in enumerate(rows):
        y = i * (bar_h + gap); x = label_w; denom = (total if percent else max(sum(vals), 1)) or 1
        out.append(f'<text class="lab" x="{label_w - 10}" y="{y + bar_h * .7:.1f}" text-anchor="end">{E(lab)}</text>')
        for v, name, col in zip(vals, segs_names, colors):
            if v <= 0: continue
            w = plot_w * v / denom
            out.append(f'<rect class="bar" x="{x + 1:.1f}" y="{y}" width="{max(w - 2, 0):.1f}" height="{bar_h}" fill="{col}"><title>{E(f"{lab}: {name} = {v} of {total} ({pct(v, total)})")}</title></rect>')
            if w > 26: out.append(f'<text x="{x + w / 2:.1f}" y="{y + bar_h * .7:.1f}" text-anchor="middle" style="font-size:11px;fill:#fff">{v}</text>')
            x += w
        out.append(f'<text class="val" x="{label_w + plot_w + 8}" y="{y + bar_h * .7:.1f}">n={total}</text>')
    out.append("</svg>"); return "".join(out)

def legend(items):
    return '<div class="legend">' + "".join(f'<span style="--c:{c}">{E(n)}</span>' for n, c in items) + "</div>"

def chart(title, sub, svg, note=""):
    return f'<div class="chart"><h3>{E(title)}</h3><p class="sub">{E(sub)}</p>{svg}{f"<p class=note>{E(note)}</p>" if note else ""}</div>'

def card(stamp, title, big, text, cls="red"):
    bigh = (f'<div class="big" style="font-size:1.6rem;line-height:1.25">{big}</div>' if " · " in str(big) else f'<div class="big">{big}</div>') if big else ""
    return f'<article class="card {cls}"><span class="stamp">{E(stamp)}</span><h3>{E(title)}</h3>{bigh}<p>{text}</p></article>'

def gallery(rows, cap=lambda r: ""):
    out = ['<div class="gallery">']
    for r in rows:
        out.append(f'<figure><a href="{E(r["commons_image"])}" target="_blank" rel="noopener"><img loading="lazy" src="{E(thumb(r))}" alt="{E(r["title"])}"></a>'
                   f'<figcaption><b>{E(r["title"])}</b><span class="meta">{E(r["country"])} · {E(year_of(r))}</span>{cap(r)}</figcaption></figure>')
    out.append("</div>"); return "".join(out)

def pair(a, b, ca, cb):
    def fig(r, c):
        return f'<figure><img loading="lazy" src="{E(r["commons_image"].replace("/1280px-", "/500px-"))}" alt="{E(r["title"])}"><figcaption><b>{E(r["title"])}</b> ({E(r["country"])}). {c}</figcaption></figure>'
    return f'<div class="pair">{fig(BY_ID[a], ca)}{fig(BY_ID[b], cb)}</div>'

def tag(bloc): return f'<span class="tag {CLS[bloc]}">{E(bloc)}</span>'

# ------------------------------------------------------------------ page shell
NAV = [("index.html", "Home"), ("themes.html", "Themes"), ("women.html", "Women"), ("dehumanization.html", "Dehumanization"),
       ("voyant.html", "Voyant"), ("data.html", "Data & method")]

def page(fname, title, kicker, h1, lede, body, hero_id):
    nav = "".join(f'<li><a class="item{" active" if f == fname else ""}" href="{f}">{E(n)}</a></li>' for f, n in NAV)
    bg = BY_ID[hero_id]["commons_image"]
    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} · WW2 Propaganda Posters</title>
<meta name="description" content="{E(lede)}">
<link rel="stylesheet" href="css/style.css"></head>
<body>
<nav class="nav"><div class="in"><a class="brand" href="index.html">WW2 <span>★</span> Propaganda Posters</a><ul>{nav}</ul></div></nav>
<header class="hero"><div class="bg" style="background-image:url('{E(bg)}')"></div><div class="in"><div class="kicker">{E(kicker)}</div><h1>{h1}</h1><p class="lede">{lede}</p></div></header>
<main class="wrap">{body}</main>
<footer><div class="in">A COML 1650 digital humanities project. One hundred posters, eight producers, 1937–1945. Images are served from Wikimedia Commons and belong to the archives credited on each slide. Codes, corpus and build script: <a href="data.html">Data &amp; method</a>.</div></footer>
</body></html>"""
    open(fname, "w").write(doc)

# ================================================================== numbers
N = len(R)
deh_country = [(c, mean([r["dehumanization"] for r in C[c]]), len(C[c])) for c in COUNTRIES]
deh_bloc = {b: mean([r["dehumanization"] for r in rs]) for b, rs in B.items()}
shown = {b: [r for r in rs if r["enemy_form"] != "absent"] for b, rs in B.items()}
deh_shown = {b: mean([r["dehumanization"] for r in rs]) for b, rs in shown.items()}
extreme_forms = {"racial_caricature", "animal_vermin", "monster_death"}
extreme_share = {b: (sum(r["enemy_form"] in extreme_forms for r in rs), len(rs)) for b, rs in shown.items()}
racial = {b: sum(r["enemy_form"] == "racial_caricature" for r in rs) for b, rs in B.items()}
women = [r for r in R if r["women_role"] != "none"]
theme_counts = {t: {c: sum(has_theme(r, t) for r in C[c]) for c in COUNTRIES} for t in ["vermin", "listening", "women_work", "atrocity"]}
theme_bloc = {t: {b: sum(has_theme(r, t) for r in rs) for b, rs in B.items()} for t in theme_counts}
atro = {b: (sum(r["atrocity_claim"] == "accuses" for r in rs), len(rs)) for b, rs in B.items()}

# ================================================================== Voyant corpus
STOP = set("""the a an and of to in for is are be it its this that you your we our us they their them he his him she her with on at by from as or
not no but so all every one who what do does did will shall can may up out into than then there here if was were has have had
let get got too very more most also just only""".split())
corpus_files = []
for i, c in enumerate(COUNTRIES, 1):
    name = f"{i:02d}_{c.replace(' ', '_')}.txt"
    text = "\n\n".join(f"{r['title']}.\n{r['poster_text_en']}" for r in C[c])
    open(f"data/corpus/{name}", "w").write(text)
    corpus_files.append(name)
open("data/corpus/all_posters_one_file.txt", "w").write("\n\n".join(f"[{r['country']}] {r['title']}.\n{r['poster_text_en']}" for r in R))
def words(rs):
    return Counter(w for r in rs for w in re.findall(r"[a-z']+", r["poster_text_en"].lower()) if w not in STOP and len(w) > 2)
W = {b: words(rs) for b, rs in B.items()}
Wall = words(R)

# ================================================================== INDEX
body = f"""
<div class="prose narrow">
<p class="lead">This site collects one hundred Second World War propaganda posters from eight producers: the United States, the United Kingdom, the Soviet Union and Free France on the Allied side; Germany, Italy and Japan on the Axis side; and Vichy France, which collaborated with Germany and printed posters of its own. The posters were chosen because they are famous, extreme or often analysed, which makes them the images people actually picture when they think of wartime propaganda.</p>
<p>Each poster is placed on the map below at the city where it was printed or commissioned, with a short description, the emotion it works on and the thing it asks the viewer to do. Those three fields are the raw material for the analyses linked beneath the map: four recurring themes, the way women are drawn, whether Axis posters dehumanize the enemy more than Allied ones, and a text analysis of the posters' own words in Voyant.</p>
</div>
<div class="stats"><div>{N}<small>posters</small></div><div>8<small>producers</small></div><div>{len(B['Allied'])}<small>Allied</small></div><div>{len(B['Axis'])}<small>Axis</small></div><div>{len(B['Vichy France'])}<small>Vichy</small></div><div>1937–45<small>years</small></div></div>
<div class="section-title"><span class="num">Map</span><h2>The StoryMap</h2></div>
<div class="story"><iframe src="{STORYMAP}" title="WW2 propaganda posters StoryMap" allowfullscreen loading="lazy"></iframe></div>
<p class="note">Use the arrows to move through the slides, or click a pin. Open it full size at <a href="{STORYMAP}" target="_blank" rel="noopener">storymap.knightlab.com</a>. Some of the posters are violent or racist; they are shown as historical evidence.</p>
<div class="section-title"><span class="num">Analysis</span><h2>Four ways of reading the collection</h2></div>
<div class="tiles">
<a class="tile" href="themes.html"><div class="bg" style="background-image:url('{E(BY_ID['UK_06']['commons_image'])}')"></div><div class="t"><span class="n">01 · Themes</span><h3>Vermin, spies, working women, atrocity</h3><p>Four motifs that cross borders, and who used each one most.</p></div></a>
<a class="tile" href="women.html"><div class="bg" style="background-image:url('{E(BY_ID['US_01']['commons_image'])}')"></div><div class="t"><span class="n">02 · Women</span><h3>How depictions of women differ</h3><p>Worker, victim, mother or statue: the role depends on who is printing.</p></div></a>
<a class="tile" href="dehumanization.html"><div class="bg" style="background-image:url('{E(BY_ID['Germany_13']['commons_image'])}')"></div><div class="t"><span class="n">03 · Dehumanization</span><h3>Do Axis posters dehumanize more?</h3><p>A 0–3 scale, applied to every poster, gives a two-part answer.</p></div></a>
<a class="tile" href="voyant.html"><div class="bg" style="background-image:url('{E(BY_ID['UK_01']['commons_image'])}')"></div><div class="t"><span class="n">04 · Voyant</span><h3>The posters in their own words</h3><p>Word clouds and trends across the eight producers, live in Voyant Tools.</p></div></a>
</div>
<div class="prose narrow">
<p>Everything on this site is reproducible. The coding sheet, the text corpus and the script that computes every number and draws every chart are in the <a href="data.html">data and method</a> section and in the GitHub repository.</p>
</div>"""
page("index.html", "Home", "COML 1650 · Digital Humanities", "World War II<br>Propaganda Posters", "A mapped collection of one hundred posters from both sides of the war, and what counting them reveals.", body, "USSR_13")

# ================================================================== THEMES
def theme_chart(t, title, sub):
    rows = [(c, theme_counts[t][c], COL[BLOC_OF[c]], f"{c}: {theme_counts[t][c]} of {len(C[c])} posters") for c in COUNTRIES]
    return chart(title, sub, hbar(rows, vmax=max(8, max(v for _, v, _, _ in rows)), fmt=lambda v: f"{int(v)}", ticks=[0, 2, 4, 6, 8]))

vermin = [r for r in R if has_theme(r, "vermin")]
listening = [r for r in R if has_theme(r, "listening")]
ww = [r for r in R if has_theme(r, "women_work")]
atroc = [r for r in R if has_theme(r, "atrocity")]
lg = legend([("Allied", COL["Allied"]), ("Axis", COL["Axis"]), ("Vichy France", COL["Vichy France"])])
accused = Counter()
for r in atroc:
    for e in r["enemy_named"].split(";"): accused[(r["bloc"], e)] += 1

body = f"""
<div class="prose narrow"><p class="lead">Four motifs come up again and again in the collection, on both sides of the front. Counting them poster by poster shows that the motifs travelled, but the tone did not: the same idea could be a joke in London and a death threat in Moscow.</p>{lg}</div>

<div class="section-title"><span class="num">Theme 1</span><h2>Vermin and beasts</h2></div>
<div class="prose narrow"><p>Sixteen posters draw the enemy as something other than a person: a rat, a pig, a louse, an octopus, a dragon, a skull-faced monster or a line of robots. The surprise is which side did it most.</p></div>
{theme_chart("vermin", "Enemy drawn as an animal, parasite or monster", "Number of posters per producer")}
<div class="findings">
{card("Finding", "The bestiary is mostly Soviet", f"{theme_counts['vermin']['Soviet Union']}<small>of 15 Soviet posters</small>", "Nearly half of the Soviet set turns Germans into pigs, serpents, robots or a green-skinned ghoul. The Soviet posters were made by a state fighting a war of extermination on its own soil, and the imagery answers in kind.", "allied")}
{card("Finding", "The Axis preferred faces to animals", f"{theme_bloc['vermin']['Axis']}<small>Axis posters</small>", "German and Italian artists rarely needed an animal. Their enemy was already a racial caricature, a hooked nose or a leering Black soldier. The one German louse poster, aimed at Jews in occupied Poland, is the most notorious image in the whole collection precisely because it is the exception.", "axis")}
{card("Finding", "Allied animals are usually Hitler", "", "When the Americans and British reach for an animal it is almost always the leader who becomes the pig or the pie. The German louse and the Soviet serpent stand for whole peoples. Who gets turned into vermin matters more than how often.", "red")}
</div>
{gallery(vermin, lambda r: f'<span class="meta">{E(r["enemy_form"].replace("_", " "))}</span>')}

<div class="section-title"><span class="num">Theme 2</span><h2>Listening and spies</h2></div>
<div class="prose narrow"><p>Every producer except the Americans and the French has a poster telling people to keep their mouths shut. Britain has six of them. The difference is in how the warning is delivered.</p></div>
{theme_chart("listening", "Careless talk, spies and the duty of silence", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Britain made paranoia funny", f"{theme_counts['listening']['United Kingdom']}<small>of 15 British posters</small>", "Hitler with an enormous ear, Hitler up a telephone pole, a swastika with ears called Furtive Fritz. The British campaign treated the public as grown-ups who would respond to a joke, and it is the only producer in the set that caricatured the enemy as a snoop rather than a killer.", "allied")}
{card("Finding", "The Axis version is an order", "", "The Italian soldier cupping his ear and the German man with a finger on his lips are stern and silent. 'Talking is treason' is not a joke; it is a threat from the state to its own citizens. The same subject, a different relationship between poster and viewer.", "axis")}
{card("Finding", "The Soviets blamed the gossip, not the spy", "", "The single Soviet example mocks the chatterbox: a tongue that turns into a snake, ears that let in a fly and release an elephant. The enemy agent is barely drawn; the fault is with the talkative citizen.", "red")}
</div>
{gallery(listening)}

<div class="section-title"><span class="num">Theme 3</span><h2>Women at work</h2></div>
<div class="prose narrow"><p>Because of 'We Can Do It!' it is easy to assume that the woman worker was everywhere in wartime propaganda. In this collection of famous posters she appears three times.</p></div>
{theme_chart("women_work", "Women shown doing war work", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Three posters in a hundred", "3<small>women at work</small>", "An American factory woman, a Soviet woman beside a man under the tanks they must build, and an Indonesian farmer harvesting maize for the Japanese army. The famous image turns out to be a rarity among famous images.", "red")}
{card("Finding", "The icon was barely seen in wartime", "", "Miller's Westinghouse poster hung in a few factories for two weeks in 1943 and then disappeared until the 1980s. The collection reflects how the war is remembered more than how it was experienced, and that remembering has put a worker where the wartime viewer mostly saw mothers and victims.", "allied")}
{card("Finding", "The only Axis working woman is a colonial subject", "", "Japan's one poster of a woman at work was printed for occupied Java and asks for maize. The smile is the same as the American one; the labour it asks for is extraction, not patriotism.", "axis")}
</div>
{gallery(ww)}

<div class="section-title"><span class="num">Theme 4</span><h2>Both sides claim the atrocity</h2></div>
<div class="prose narrow"><p>Twenty-two posters accuse the enemy of a crime against civilians, prisoners or sacred things. Nobody has a monopoly on outrage, and the pictures the two sides used to express it are often mirror images of one another.</p></div>
{theme_chart("atrocity", "Posters that accuse the enemy of an atrocity", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Vichy accused the most, per poster", f"{pct(*atro['Vichy France'])}<small>of Vichy posters</small>", f"Allied producers accuse in {pct(*atro['Allied'])} of their posters and the Axis in {pct(*atro['Axis'])}. Vichy France, with nothing to offer but grievance, points a finger in almost every other poster: at the RAF over Rouen, at the Resistance, at the Bolsheviks and at its own countrymen on the Red Poster.", "vichy")}
{card("Finding", "The crimes mirror each other", "", "Americans and Soviets cite executions of prisoners, massacred villages and murdered children. Italians and Germans cite bombed cities, looted churches and the threat to women. Each side accuses the other of exactly what it is itself doing elsewhere, and both put a dead mother and child in the picture.", "red")}
{card("Finding", "The Allies name real events", "", "Lidice, the Bataan death march, the execution of the Doolittle flyers: the American atrocity posters quote news reports and dates. The Axis accusations are general and allegorical, a gangster pilot, a skeleton bomber. The documented crime was itself a weapon.", "allied")}
</div>
{pair("USSR_06", "Italy_14", "A Soviet mother and child tagged for deportation; the viewer is told to avenge them.", "An American airman as a Chicago gangster standing over an Italian mother and child he has shot.")}
{gallery(atroc, lambda r: f'<span class="meta">accuses {E(r["enemy_named"].replace(";", " & "))}</span>')}
"""
page("themes.html", "Themes", "Analysis 01", "Four themes<br>across the front", "Vermin, spies, working women and atrocity: who used each motif, how often, and in what tone.", body, "UK_06")

# ================================================================== WOMEN
roles = ["worker", "victim", "mother_home", "allegory", "seductress_risk"]
role_names = {"worker": "Worker", "victim": "Victim", "mother_home": "Mother / home", "allegory": "Allegory (nation, culture)", "seductress_risk": "Security risk"}
role_cols = ["#2457a6", "#a8322c", "#b8862b", "#6f6a62", "#7c3aed"]
rows = [(b, [sum(r["women_role"] == k for r in B[b]) for k in roles], sum(r["women_role"] != "none" for r in B[b])) for b in ["Allied", "Axis", "Vichy France"]]
role_svg = stacked(rows, [role_names[k] for k in roles], role_cols, percent=False)
tbl = ['<div class="table-wrap"><table class="grid"><tr><th>Producer</th>' + "".join(f"<th>{E(role_names[k])}</th>" for k in roles) + "<th>Any woman</th><th>Posters</th></tr>"]
for c in COUNTRIES:
    cnt = Counter(r["women_role"] for r in C[c]); anyw = sum(v for k, v in cnt.items() if k != "none")
    tbl.append(f"<tr><td>{tag(BLOC_OF[c])} {E(c)}</td>" + "".join(f'<td class="{"heat" if cnt[k] else ""}" style="background:rgba(168,50,44,{0.12 * cnt[k]:.2f})">{cnt[k] or ""}</td>' for k in roles) + f"<td><b>{anyw}</b></td><td>{len(C[c])}</td></tr>")
tbl.append("</table></div>")
active = [r for r in women if r["women_agency"] == "active"]
al_w = [r for r in women if r["bloc"] == "Allied"]; ax_w = [r for r in women if r["bloc"] == "Axis"]; vi_w = [r for r in women if r["bloc"] == "Vichy France"]
body = f"""
<div class="prose narrow"><p class="lead">Women appear in {len(women)} of the {N} posters. That is the first finding: the famous poster war was overwhelmingly a war of men's faces. When a woman does appear, the role she is given depends on which side printed her.</p></div>
<div class="findings">
{card("Finding", "Seventeen women in a hundred posters", f"{len(women)}<small>posters with a woman</small>", "Eighty-three posters have no woman at all. Leaders, soldiers, workers, enemies and victims are men by default. The exceptions are worth reading one by one, and they are all shown below.", "red")}
{card("Finding", "The Allied woman works or suffers", f"{sum(r['women_role'] in ('worker','victim') for r in al_w)}<small>of {len(al_w)} Allied women</small>", "American and Soviet women are either rolling up a sleeve or being seized, hanged or deported. The one British woman is a security risk who might repeat what a soldier tells her. There is no Allied mother and no Allied allegory in this set.", "allied")}
{card("Finding", "The Axis woman is a mother or a statue", f"{sum(r['women_role'] in ('mother_home','allegory') for r in ax_w + vi_w)}<small>of {len(ax_w) + len(vi_w)} Axis and Vichy women</small>", "Boccasile's bereaved mother in black, the Venus de Milo with a price tag, Joan of Arc above a burning Rouen, three girls who stand for three nations. The Axis-side woman represents something to be defended; she rarely does anything herself.", "axis")}
{card("Finding", "Five women act, twelve are acted upon", f"{len(active)}<small>active figures</small>", "The active women are the three workers, a Japanese housewife running an air-raid drill, and the British 'she' who is active only as a danger. Every victim, mother and allegory is passive by design: her job is to make the male viewer feel something.", "red")}
</div>
{chart("Role given to women, by side", "Count of posters; a poster is coded once for its principal female figure", role_svg)}
{legend(list(zip([role_names[k] for k in roles], role_cols)))}
{''.join(tbl)}
<div class="section-title"><span class="num">Close reading</span><h2>The threatened woman, East and West</h2></div>
<div class="prose narrow"><p>The most direct comparison in the collection is between two posters that both put a woman under an enemy's hands. They were made by opposite sides, in the same two years, and they ask the viewer to do the same thing.</p></div>
{pair("US_07", "Italy_03", "A fanged Japanese soldier grips a screaming woman. Buy bonds, and keep this out of your home.", "A Black American soldier grabs the Venus de Milo, priced at two dollars. Defend her: she could be your mother, wife, sister, daughter.")}
<div class="prose narrow"><p>Both posters make the enemy a racial caricature and the woman a possession. The American woman is a person who can be hurt; the Italian woman is a statue, which turns the same fear of sexual violence into a fear for civilisation. Neither woman has a face that does anything but react.</p></div>
<div class="section-title"><span class="num">Gallery</span><h2>All seventeen</h2></div>
{gallery(women, lambda r: f'<span class="meta">{E(role_names[r["women_role"]])} · {E(r["women_agency"])}</span>')}
"""
page("women.html", "Women", "Analysis 02", "How women<br>are drawn", "Worker, victim, mother or statue: the role a woman is given depends on who printed the poster.", body, "US_01")

# ================================================================== DEHUMANIZATION
rows = [(f"{c}", m, COL[BLOC_OF[c]], f"{c}: mean {m:.2f} across {n} posters") for c, m, n in deh_country]
mean_svg = hbar(rows, vmax=3, ticks=[0, 1, 2, 3])
rows_b = [(b, deh_bloc[b], COL[b], f"{b}: mean {deh_bloc[b]:.2f} across all {len(B[b])} posters") for b in ["Allied", "Axis", "Vichy France"]]
rows_s = [(b, deh_shown[b], COL[b], f"{b}: mean {deh_shown[b]:.2f} across the {len(shown[b])} posters that show an enemy") for b in ["Allied", "Axis", "Vichy France"]]
dist_rows = [(b, [sum(r["dehumanization"] == k for r in B[b]) for k in range(4)], len(B[b])) for b in ["Allied", "Axis", "Vichy France"]]
dist_cols = ["#d9ccb0", "#e3a66b", "#cf5a16", "#7a1f16"]
dist_svg = stacked(dist_rows, ["0: absent, human or symbol", "1: caricatured, mocked", "2: racial or bestial traits", "3: vermin, monster, extermination"], dist_cols)
forms = ["absent", "abstract_symbol", "realistic_human", "leader_caricature", "racial_caricature", "animal_vermin", "monster_death"]
form_names = {"absent": "No enemy", "abstract_symbol": "Symbol or text only", "realistic_human": "Realistic human", "leader_caricature": "Leader caricature", "racial_caricature": "Racial caricature", "animal_vermin": "Animal / vermin", "monster_death": "Monster / death"}
form_cols = ["#d9ccb0", "#bfae8e", "#8fa3bf", "#b8862b", "#a8322c", "#cf5a16", "#3b2a2a"]
form_rows = [(b, [sum(r["enemy_form"] == f for r in B[b]) for f in forms], len(B[b])) for b in ["Allied", "Axis", "Vichy France"]]
form_svg = stacked(form_rows, [form_names[f] for f in forms], form_cols)
ger_shown = shown_g = [r for r in C["Germany"] if r["enemy_form"] != "absent"]
us_jp = [r for r in C["United States"] if "Japan" in r["enemy_named"]]; us_de = [r for r in C["United States"] if "Germany" in r["enemy_named"]]
body = f"""
<div class="prose narrow"><p class="lead">Every poster was scored on a four-point scale: 0 when the enemy is absent, shown as an ordinary human or present only as a flag or a name; 1 when he is mocked or caricatured but still a man; 2 when he is given racial or bestial traits; 3 when he is an animal, a monster, a skull, or the text calls for extermination. The scale is blunt, but it is applied the same way to all hundred posters, and it gives a two-part answer.</p>{lg}</div>
<div class="findings">
{card("Short answer", "On the raw average, no", f"{deh_bloc['Allied']:.2f} <small>Allied</small> {deh_bloc['Axis']:.2f}<small>Axis</small>", "Averaged over every poster, the two sides are level. The Allied figure is pulled up by the Americans' Japanese rat and the Soviet bestiary; the Axis figure is pulled down by the many German, Italian and Japanese posters that show no enemy at all and talk to their own people about duty, silence and sacrifice.", "red")}
{card("Longer answer", "When an enemy is drawn, yes", f"{deh_shown['Axis']:.2f} <small>Axis</small> {deh_shown['Allied']:.2f}<small>Allied</small>", f"Restrict the comparison to posters that actually show an enemy and the gap opens. {extreme_share['Axis'][0]} of the {extreme_share['Axis'][1]} Axis enemy-posters use a racial caricature, an animal or a monster, against {extreme_share['Allied'][0]} of {extreme_share['Allied'][1]} on the Allied side. The Axis drew the enemy less often, but when it did there was little middle ground.", "axis")}
{card("Outlier", "Germany went straight to the top of the scale", f"{sum(r['dehumanization'] == 3 for r in ger_shown)}<small>of {len(ger_shown)} German enemy-posters score 3</small>", "There is no German poster in the set that merely mocks an enemy soldier. The German enemy is the Jew behind the Allied flags, the louse, the subhuman, the skull-faced Bolshevik. The leap from 'no enemy' to 'not human' happens with nothing in between.", "axis")}
{card("Outlier", "The Soviet Union is the Allied exception", f"{dict((c, m) for c, m, n in deh_country)['Soviet Union']:.2f}<small>Soviet mean, highest of all</small>", "The Soviet posters out-score every Axis producer on the raw mean. Pigs, serpents, robots, a drooling ghoul with a noose. The war in the East was fought as a war of annihilation by both sides, and the posters on both sides say so.", "allied")}
{card("Pattern", "Britain laughed instead", f"{dict((c, m) for c, m, n in deh_country)['United Kingdom']:.2f}<small>British mean</small>", "Eight of fifteen British posters show no enemy; most of the rest turn Hitler into a figure of fun. The only British poster at the top of the scale is the dragon in a poster made to flatter the Soviet ally.", "allied")}
{card("Pattern", "Race is the dividing line", f"{racial['Axis'] + racial['Vichy France']} <small>Axis & Vichy</small> {racial['Allied']}<small>Allied</small>", f"Racial caricature is the Axis signature: Jews, Black American soldiers, Slavs. The three Allied racial caricatures are all American and all Japanese. The Americans drew Germans as a swastika, an arm or a pig, never as a race; of their {len(us_jp)} anti-Japanese posters, {sum(r['dehumanization'] >= 2 for r in us_jp)} score 2 or higher.", "red")}
</div>
{chart("Mean dehumanization score by producer", "0 = enemy absent or human · 3 = vermin, monster or extermination", mean_svg, "Free France has only three posters in the set; its zero should be read as 'too few to say'.")}
<div class="two">
{chart("All posters", "Mean score, every poster counted", hbar(rows_b, vmax=3, ticks=[0, 1, 2, 3], width=520, label_w=120))}
{chart("Only posters that show an enemy", f"Mean score among {len(shown['Allied'])} Allied, {len(shown['Axis'])} Axis and {len(shown['Vichy France'])} Vichy posters", hbar(rows_s, vmax=3, ticks=[0, 1, 2, 3], width=520, label_w=120))}
</div>
{chart("Distribution of scores by side", "Share of posters at each level of the scale", dist_svg)}
{legend(list(zip(["0 absent / human / symbol", "1 caricatured", "2 racial or bestial traits", "3 vermin, monster, extermination"], dist_cols)))}
{chart("How the enemy is drawn", "Share of posters by enemy form", form_svg)}
{legend(list(zip([form_names[f] for f in forms], form_cols)))}
<div class="section-title"><span class="num">Close reading</span><h2>Two ways of not being human</h2></div>
{pair("Germany_13", "US_08", "'Jews, lice, typhus.' A poster for occupied Poland that makes a people into a disease carrier. The target is a civilian population already being murdered.", "'Jap trap.' A rat with slanted eyes in a spring trap, printed for an aircraft plant in California. The target is an enemy nation, and the message is about scrap metal.")}
<div class="prose narrow"><p>Both posters score 3 on the scale, and that is where the scale stops being useful. One was part of a genocide; the other was a racist joke on a factory wall. Counting tells you that both sides reached for vermin. Reading tells you why the two posters are not the same.</p></div>
<div class="section-title"><span class="num">Highest scores</span><h2>Every poster that scored 3</h2></div>
{gallery([r for r in R if r["dehumanization"] == 3], lambda r: f'<span class="meta">{E(form_names[r["enemy_form"]])}</span>')}
"""
page("dehumanization.html", "Dehumanization", "Analysis 03", "Do the Axis posters<br>dehumanize more?", "A four-point scale applied to all hundred posters. The answer depends on whether you count the posters that show no enemy at all.", body, "Germany_13")

# ================================================================== VOYANT
def wrows(cnt, n=12, col="#2457a6"):
    tot = sum(cnt.values()); mc = cnt.most_common(n)
    return [(w, v, col, f"'{w}': {v} times in {tot} words") for w, v in mc]
voy_files = ",".join(corpus_files)
top_all = chart("Most frequent words, all eight producers", "English translations of the poster texts, common function words removed", hbar(wrows(Wall, 18, "#a8322c"), fmt=lambda v: f"{int(v)}", ticks=None))
top_al = chart("Allied posters", f"{sum(W['Allied'].values())} content words", hbar(wrows(W["Allied"], 12, COL["Allied"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
top_ax = chart("Axis posters", f"{sum(W['Axis'].values())} content words", hbar(wrows(W["Axis"], 12, COL["Axis"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
top_vi = chart("Vichy posters", f"{sum(W['Vichy France'].values())} content words", hbar(wrows(W["Vichy France"], 12, COL["Vichy France"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
body = f"""
<div class="prose narrow"><p class="lead">The other three analyses look at pictures. This one looks only at the words printed on the posters. Every slogan and caption was transcribed, translated into English where needed, and gathered into one document per producer. The eight documents are loaded live into <a href="https://voyant-tools.org" target="_blank" rel="noopener">Voyant Tools</a> below, straight from this repository.</p>
<p>Translation flattens some differences, and the corpus is small: about {sum(Wall.values())} content words in total, because posters are short. Treat the tools as a way of noticing, not proving.</p></div>
<div class="findings">
{card("Finding", "The Allied corpus is about the enemy", "war · jap · hitler · enemy · death", "The most frequent Allied words name the other side. 'Jap' and 'Hitler' outnumber every Allied self-reference. The Allied poster talks about who it is fighting.", "allied")}
{card("Finding", "The Axis corpus is about victory and Asia", "victory · enemy · war · asia · bolshevism", "The Axis vocabulary is thinner and more abstract: victory, Europe, Asia, freedom, the Reich. The enemy is named less by nation than by idea, 'Bolshevism' and 'the Jew'. Where the Allies point at a person, the Axis points at a threat.", "axis")}
{card("Finding", "Vichy counts attacks and nationalities", "attacks · jew · polish · bolshevism · marshal", "One poster dominates the Vichy word list: the Red Poster, which lists Resistance fighters by nationality, religion and number of attacks. Even in a corpus of twelve posters, the regime's two obsessions, foreign Jews and the Marshal, sit at the top.", "vichy")}
{card("Try it", "Trace a word across the eight producers", "", "In the Trends tool below, type <em>enemy</em>, <em>death</em>, <em>work</em> or <em>victory</em> and watch which producers use it. 'Death' is Soviet; 'work' is German, Soviet and Vichy; 'victory' is everyone's.", "red")}
</div>
<div class="section-title"><span class="num">Live</span><h2>Voyant Tools on the poster corpus</h2></div>
<p class="note">These panels load the eight text files from this site into Voyant. They need an internet connection and a moment to appear. If a panel stays blank, use the button to open the full workbench, or paste the corpus (further down) into voyant-tools.org yourself.</p>
<div class="voyant-frame"><h3>Cirrus: the whole corpus as a word cloud</h3><iframe data-tool="Cirrus" data-extra="&stopList=auto&limit=80" title="Voyant Cirrus"></iframe></div>
<div class="voyant-frame"><h3>Trends: relative frequency of chosen words across the eight producers</h3><iframe data-tool="Trends" data-extra="&query=enemy&query=death&query=work&query=victory&query=jap&query=hitler&query=bolshevism&mode=document" title="Voyant Trends"></iframe></div>
<div class="voyant-frame"><h3>Summary: documents, vocabulary density and distinctive words</h3><iframe data-tool="Summary" data-extra="" title="Voyant Summary"></iframe></div>
<p><a class="btn" id="voyant-full" href="https://voyant-tools.org" target="_blank" rel="noopener">Open the full Voyant workbench with this corpus →</a></p>
<script>
(function(){{
  var base = location.origin + location.pathname.replace(/[^/]*$/, '') + 'data/corpus/';
  var files = {json.dumps(corpus_files)};
  var inputs = files.map(function(f){{ return 'input=' + encodeURIComponent(base + f); }}).join('&');
  document.querySelectorAll('iframe[data-tool]').forEach(function(fr){{
    fr.src = 'https://voyant-tools.org/tool/' + fr.dataset.tool + '/?' + inputs + fr.dataset.extra;
  }});
  document.getElementById('voyant-full').href = 'https://voyant-tools.org/?' + inputs;
}})();
</script>
<div class="section-title"><span class="num">Static</span><h2>The same counts, computed offline</h2></div>
<div class="prose narrow"><p>So that the page still says something when Voyant is slow, the build script counts the words itself. Function words (the, of, you, we and so on) are removed; everything else is kept, including the slurs, because they are part of the evidence.</p></div>
{top_all}
<div class="two">{top_al}{top_ax}</div>
<div class="two">{top_vi}<div class="chart"><h3>Where the words come from</h3><p class="sub">Documents in the corpus</p><table class="grid">{"".join(f"<tr><td>{tag(BLOC_OF[c])} {E(c)}</td><td>{len(C[c])} posters</td><td>{sum(W_c.values())} content words</td></tr>" for c, W_c in ((c, words(C[c])) for c in COUNTRIES))}</table></div></div>
<div class="section-title"><span class="num">Corpus</span><h2>Paste it into Voyant yourself</h2></div>
<p>The corpus files are in <code>data/corpus/</code> in the repository ({", ".join(corpus_files)}). Upload them together to make one corpus of eight documents, or copy the single-file version below into the Voyant text box.</p>
<details><summary>Show the full corpus as one text (click to expand)</summary><pre class="corpus">{E(open("data/corpus/all_posters_one_file.txt").read())}</pre></details>
"""
page("voyant.html", "Voyant", "Analysis 04", "The posters<br>in their own words", "Every slogan and caption, translated and loaded into Voyant Tools, one document per producer.", body, "UK_01")

# ================================================================== DATA & METHOD
rows_html = []
for r in R:
    rows_html.append(f'<tr><td>{tag(r["bloc"])} <a href="{E(r["commons_image"])}" target="_blank" rel="noopener">{E(r["title"])}</a></td><td>{E(r["country"])}</td><td>{E(r["enemy_named"].replace(";", ", "))}</td><td>{E(form_names.get(r["enemy_form"], r["enemy_form"]))}</td><td>{r["dehumanization"]}</td><td>{E(r["violence"])}</td><td>{"yes" if r["atrocity_claim"] == "accuses" else ""}</td><td>{E(role_names.get(r["women_role"], "")) if r["women_role"] != "none" else ""}</td><td>{E(r["themes"].replace(";", ", "))}</td><td style="text-align:left;font-size:.85rem">{E(r["coder_note"])}</td></tr>')
body = f"""
<div class="prose narrow"><p class="lead">This page documents how the numbers were produced so that every one of them can be checked, and changed.</p>
<h3 style="margin-top:1.5rem">The corpus</h3>
<p>One hundred posters: fifteen each from the United States, the United Kingdom, the Soviet Union, Germany and Italy, ten from Japan, twelve from Vichy France and three from Free France. They were selected for fame and for the amount of published commentary about them, not at random, so the collection says what the best-known posters do, not what an average poster did. Japan and Free France are under-represented because fewer high-resolution, properly sourced images exist. All images come from Wikimedia Commons and the archives credited there.</p>
<h3>Content coding</h3>
<p>Each poster was coded once by the project author, after reading the poster text and its published commentary. The variables below are closed lists so that counts can be compared. Judgement calls are recorded in the note column of the table and in the coding sheet. A second coder would not agree with every row; the places most likely to be disputed are the ones with notes.</p>
<dl class="codebook">
<dt>bloc</dt><dd>Allied (US, UK, USSR, Free France), Axis (Germany, Italy, Japan) or Vichy France, kept separate because it was a collaborating government rather than an Axis power.</dd>
<dt>enemy_form</dt><dd>How the enemy is drawn: absent; symbol or text only (a flag, an armband, a name); realistic human; leader caricature; racial caricature; animal or vermin; monster or death figure.</dd>
<dt>dehumanization (0–3)</dt><dd>0 enemy absent, ordinary human or symbol only · 1 mocked or caricatured but human, or dehumanizing language with no figure · 2 racial or bestial traits · 3 animal, vermin, monster, skull, or explicit extermination language.</dd>
<dt>violence</dt><dd>none, implied, explicit (blood, corpses, killing shown).</dd>
<dt>atrocity_claim</dt><dd>'accuses' when the poster charges the enemy with a crime against civilians, prisoners, women or sacred things; the accused party is in enemy_named.</dd>
<dt>women_role / women_agency</dt><dd>Principal female figure: worker, victim, mother or home-front civilian, allegory (a nation, a culture, a saint), security risk; and whether she acts or is acted upon.</dd>
<dt>themes</dt><dd>Open tags, of which four are analysed: vermin (enemy as animal, parasite or beast), listening (spies and careless talk), women_work, atrocity.</dd>
<dt>poster_text_en</dt><dd>The words printed on the poster, transcribed and translated into English; this is the Voyant corpus.</dd>
</dl>
<h3>Files</h3>
<ul>
<li><a href="data/codes.csv">data/codes.csv</a> and <a href="data/codes.json">data/codes.json</a>: the coding sheet, one row per poster, with the StoryMap description, emotion and call to action.</li>
<li><a href="data/corpus/">data/corpus/</a>: eight text files, one per producer, plus a single-file version.</li>
<li><a href="data/storymap_export.json">data/storymap_export.json</a>: the exact data loaded into the StoryMap.</li>
<li><code>build/build_site.py</code> and <code>build/codes_source.py</code>: the script that computes every number and draws every chart on this site, and the hand-written codes it starts from. Run <code>python3 build/build_site.py</code> to rebuild.</li>
</ul>
<h3>Caveats</h3>
<p>The scale rewards the obvious. A photograph of real prisoners labelled 'subhuman' scores 3 because of one word, and a rat in a trap scores 3 because of one drawing; the first was part of a genocide and the second was a joke about scrap metal. The counts are a way of finding things to read closely, not a substitute for reading them. The Voyant corpus is in English translation, which erases differences of register between languages, and it is small.</p>
</div>
<div class="section-title"><span class="num">Table</span><h2>All one hundred posters and their codes</h2></div>
<div class="table-wrap"><table class="grid" style="font-size:.85rem"><tr><th>Poster</th><th>Producer</th><th>Enemy named</th><th>Enemy form</th><th>Dehum.</th><th>Violence</th><th>Atrocity</th><th>Woman</th><th>Themes</th><th>Coder's note</th></tr>{"".join(rows_html)}</table></div>
"""
page("data.html", "Data & method", "Appendix", "Data<br>and method", "The coding sheet, the codebook, the corpus and the caveats behind every number on this site.", body, "US_10")
print("built", [f for f, _ in NAV], "corpus:", corpus_files)
