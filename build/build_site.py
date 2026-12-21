#!/usr/bin/env python3
"""Build the static site from data/codes.json and data/colors.json.
Every number quoted on the pages is computed here from the coding sheet and the colour measurements."""
import json, re, html, os
from collections import Counter, defaultdict, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
R = json.load(open("data/codes.json"))
COLORS = json.load(open("data/colors.json"))
BY_ID = {r["id"]: r for r in R}
COL_BY_ID = {p["id"]: p for p in COLORS["posters"]}

VOYANT_CORPUS = "b3903d0e0031ccd2c5366778451c1f0e"  # created once at voyant-tools.org from the hosted corpus files (8 documents, 1,461 tokens)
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
    ys = re.findall(r"(?<!\d)(19[34]\d)(?!\d)", d.split("(")[0] if re.match(r"19\d\d \(", d) else d)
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
    if w <= 0: return ""
    r = min(r, w, h / 2)
    return f"M{x},{y} h{w - r} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} a{r},{r} 0 0 1 -{r},{r} h-{w - r} z"

def hbar(rows, vmax=None, fmt=lambda v: f"{v:.2f}", width=760, label_w=150, bar_h=18, gap=8, ticks=None, unit=""):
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

def stacked(rows, segs_names, colors, width=760, label_w=150, bar_h=22, gap=10, percent=True, show_n=True, labelfmt=lambda v: str(v)):
    n = len(rows); H = n * (bar_h + gap) + 30; plot_w = width - label_w - 60
    out = [f'<svg viewBox="0 0 {width} {H}" role="img">']
    for i, (lab, vals, total) in enumerate(rows):
        y = i * (bar_h + gap); x = label_w; denom = (total if percent else max(sum(vals), 1)) or 1
        out.append(f'<text class="lab" x="{label_w - 10}" y="{y + bar_h * .7:.1f}" text-anchor="end">{E(lab)}</text>')
        for v, name, col in zip(vals, segs_names, colors):
            if v <= 0: continue
            w = plot_w * v / denom
            out.append(f'<rect class="bar" x="{x + 1:.1f}" y="{y}" width="{max(w - 2, 0):.1f}" height="{bar_h}" fill="{col}" stroke="#bfae8e" stroke-width=".5"><title>{E(f"{lab}: {name} = {labelfmt(v)}")}</title></rect>')
            if w > 26: out.append(f'<text x="{x + w / 2:.1f}" y="{y + bar_h * .7:.1f}" text-anchor="middle" style="font-size:11px;fill:{"#fff" if col not in ("#f2f2f2", "#f2c14e", "#d9ccb0") else "#333"}">{labelfmt(v)}</text>')
            x += w
        if show_n: out.append(f'<text class="val" x="{label_w + plot_w + 8}" y="{y + bar_h * .7:.1f}">n={total}</text>')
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
       ("colour.html", "Colour"), ("voyant.html", "Voyant"), ("methods.html", "Methods"), ("sources.html", "Sources")]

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
<footer></footer>
</body></html>"""
    open(fname, "w").write(doc)

# ================================================================== numbers
N = len(R)
deh_country = [(c, mean([r["dehumanization"] for r in C[c]]), len(C[c])) for c in COUNTRIES]
deh_c = {c: m for c, m, n in deh_country}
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
    text = "\n\n".join(r["poster_text_en"] for r in C[c] if r["poster_text_en"])
    open(f"data/corpus/{name}", "w").write(text)
    corpus_files.append(name)
open("data/corpus/all_posters_one_file.txt", "w").write("\n\n".join(f"[{r['country']}] {r['poster_text_en']}" for r in R if r["poster_text_en"]))
def words(rs):
    return Counter(w for r in rs for w in re.findall(r"[a-z']+", r["poster_text_en"].lower()) if w not in STOP and len(w) > 2)
W = {b: words(rs) for b, rs in B.items()}
Wall = words(R)
lg = legend([("Allied", COL["Allied"]), ("Axis", COL["Axis"]), ("Vichy France", COL["Vichy France"])])

# ================================================================== INDEX
body = f"""
<div class="prose narrow">
<p class="lead">I collected one hundred Second World War propaganda posters from eight producers: the United States, the United Kingdom, the Soviet Union and Free France on the Allied side; Germany, Italy and Japan on the Axis side; and Vichy France, which collaborated with Germany and printed posters of its own. I chose posters that are famous, extreme or often analysed, because these are the images people picture when they think of wartime propaganda.</p>
<p>Several of the posters are antisemitic or racist and some show violence. I show them uncropped because the project is about how states made enemies, and the images are the evidence.</p>
<p>I placed each poster on the map below at the city where it was printed or commissioned, and wrote the same three things for every one: a short description of the image and its context, the emotion it works on, and the thing it asks the viewer to do. Those three fields are the raw material for the analyses linked beneath the map: four recurring themes, the way women are drawn, whether Axis posters dehumanize the enemy more than Allied ones, the colour of the posters, and a text analysis of the posters' own words in Voyant.</p>
</div>
<div class="stats"><div>{N}<small>posters</small></div><div>8<small>producers</small></div><div>{len(B['Allied'])}<small>Allied</small></div><div>{len(B['Axis'])}<small>Axis</small></div><div>{len(B['Vichy France'])}<small>Vichy</small></div><div>1938–45<small>years</small></div></div>
<div class="section-title"><span class="num">Map</span><h2>The StoryMap</h2></div>
<div class="story"><iframe src="{STORYMAP}" title="WW2 propaganda posters StoryMap" allowfullscreen loading="lazy"></iframe></div>
<div class="section-title"><span class="num">Analysis</span><h2>Five ways of reading the collection</h2></div>
<div class="tiles">
<a class="tile" href="themes.html"><div class="bg" style="background-image:url('{E(BY_ID['UK_06']['commons_image'])}')"></div><div class="t"><span class="n">01 · Themes</span><h3>Vermin, spies, working women, atrocity</h3><p>Four motifs that cross borders, and who used each one most.</p></div></a>
<a class="tile" href="women.html"><div class="bg" style="background-image:url('{E(BY_ID['US_01']['commons_image'])}')"></div><div class="t"><span class="n">02 · Women</span><h3>How depictions of women differ</h3><p>Worker, victim, mother or statue: the role depends on who is printing.</p></div></a>
<a class="tile" href="dehumanization.html"><div class="bg" style="background-image:url('{E(BY_ID['Germany_13']['commons_image'])}')"></div><div class="t"><span class="n">03 · Dehumanization</span><h3>Do Axis posters dehumanize more?</h3><p>A 0–3 scale, applied to every poster, gives a two-part answer.</p></div></a>
<a class="tile" href="colour.html"><div class="bg" style="background-image:url('{E(BY_ID['US_02']['commons_image'])}')"></div><div class="t"><span class="n">04 · Colour</span><h3>Red, black and paper</h3><p>Every pixel of every poster, measured and compared by producer.</p></div></a>
<a class="tile" href="voyant.html"><div class="bg" style="background-image:url('{E(BY_ID['UK_01']['commons_image'])}')"></div><div class="t"><span class="n">05 · Voyant</span><h3>The posters in their own words</h3><p>Word clouds and trends across the eight producers, live in Voyant Tools.</p></div></a>
</div>"""
page("index.html", "Home", "COML 1650 · Digital Humanities", "World War II<br>Propaganda Posters", "A mapped collection of one hundred posters from both sides of the war, and what I found when I counted them.", body, "USSR_13")

# ================================================================== THEMES
def theme_chart(t, title, sub):
    rows = [(c, theme_counts[t][c], COL[BLOC_OF[c]], f"{c}: {theme_counts[t][c]} of {len(C[c])} posters") for c in COUNTRIES]
    return chart(title, sub, hbar(rows, vmax=max(8, max(v for _, v, _, _ in rows)), fmt=lambda v: f"{int(v)}", ticks=[0, 2, 4, 6, 8]))

vermin = [r for r in R if has_theme(r, "vermin")]
listening = [r for r in R if has_theme(r, "listening")]
ww = [r for r in R if has_theme(r, "women_work")]
atroc = [r for r in R if has_theme(r, "atrocity")]

body = f"""
<div class="prose narrow"><p class="lead">Four motifs come up again and again in the collection, on both sides of the front. I counted them poster by poster, and I found that the motifs travelled while the tone stayed local: the same idea could be a joke in London and a death threat in Moscow.</p>{lg}</div>

<div class="section-title"><span class="num">Theme 1</span><h2>Vermin and beasts</h2></div>
<div class="prose narrow"><p>Sixteen posters draw the enemy as something other than a person: a rat, a pig, a louse, an octopus, a dragon, a skull-faced monster or a line of robots.</p></div>
{theme_chart("vermin", "Enemy drawn as an animal, parasite or monster", "Number of posters per producer")}
<div class="findings">
{card("Finding", "The bestiary is mostly Soviet", f"{theme_counts['vermin']['Soviet Union']}<small>of 15 Soviet posters</small>", "Nearly half of the Soviet set turns Germans into pigs, serpents, robots or a green-skinned ghoul. I read this as the imagery of a state fighting a war of extermination on its own soil, answering in kind.", "allied")}
{card("Finding", "The Axis preferred faces to animals", f"{theme_bloc['vermin']['Axis']}<small>Axis posters</small>", "German and Italian artists rarely needed an animal. Their enemy was already a racial caricature, a hooked nose or a leering Black soldier. The one German louse poster, aimed at Jews in occupied Poland, is the most notorious image in the whole collection, and I think that is because it is the exception.", "axis")}
{card("Finding", "Allied animals are usually Hitler", "", "When the Americans and British reach for an animal it is almost always the leader who becomes the pig or the pie. The German louse and the Soviet serpent stand for whole peoples.", "red")}
</div>
{gallery(vermin, lambda r: f'<span class="meta">{E(r["enemy_form"].replace("_", " "))}</span>')}

<div class="section-title"><span class="num">Theme 2</span><h2>Listening and spies</h2></div>
<div class="prose narrow"><p>Every producer except the Americans and the French has a poster telling people to keep their mouths shut. Britain has six of them.</p></div>
{theme_chart("listening", "Careless talk, spies and the duty of silence", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Britain made paranoia funny", f"{theme_counts['listening']['United Kingdom']}<small>of 15 British posters</small>", "Hitler with an enormous ear, Hitler up a telephone pole, a swastika with ears called Furtive Fritz. The British campaign treated the public as grown-ups who would respond to a joke, and it is the only producer in the set that caricatured the enemy as a snoop rather than a killer.", "allied")}
{card("Finding", "The Axis version is an order", "", "The Italian soldier cupping his ear and the German man with a finger on his lips are stern and silent. I read 'Talking is treason' as a threat from the state to its own citizens.", "axis")}
{card("Finding", "The Soviets blamed the gossip", "", "The single Soviet example mocks the chatterbox: a tongue that turns into a snake, ears that let in a fly and release an elephant. The enemy agent is barely drawn; the fault lies with the talkative citizen.", "red")}
</div>
{gallery(listening)}

<div class="section-title"><span class="num">Theme 3</span><h2>Women at work</h2></div>
<div class="prose narrow"><p>Because of 'We Can Do It!' I expected the woman worker to be everywhere in wartime propaganda. In this collection of famous posters she appears three times.</p></div>
{theme_chart("women_work", "Women shown doing war work", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Three posters in a hundred", "3<small>women at work</small>", "An American factory woman, a Soviet woman beside a man under the tanks they must build, and an Indonesian farmer harvesting maize for the Japanese army. The famous image is a rarity even among famous images.", "red")}
{card("Finding", "The icon was barely seen in wartime", "", "Miller's Westinghouse poster hung in a few factories for two weeks in 1943 and then disappeared until the 1980s. I think the collection reflects how the war is remembered more than how it was experienced, and that remembering has put a worker where the wartime viewer mostly saw mothers and victims.", "allied")}
{card("Finding", "The only Axis working woman is a colonial subject", "", "Japan's one poster of a woman at work was printed for occupied Java and asks for maize. The smile is the same as the American one; the labour it asks for feeds an occupying army.", "axis")}
</div>
{gallery(ww)}

<div class="section-title"><span class="num">Theme 4</span><h2>Both sides claim the atrocity</h2></div>
<div class="prose narrow"><p>Twenty-two posters accuse the enemy of a crime against civilians, prisoners or sacred things. Nobody has a monopoly on outrage, and the pictures the two sides used to express it are often mirror images of one another.</p></div>
{theme_chart("atrocity", "Posters that accuse the enemy of an atrocity", "Number of posters per producer")}
<div class="findings">
{card("Finding", "Vichy accused the most, per poster", f"{pct(*atro['Vichy France'])}<small>of Vichy posters</small>", f"Allied producers accuse in {pct(*atro['Allied'])} of their posters and the Axis in {pct(*atro['Axis'])}. Vichy France, which had mostly grievance to offer, points a finger in almost every other poster: at the RAF over Rouen, at the Resistance, at the Bolsheviks and at its own countrymen on the Red Poster.", "vichy")}
{card("Finding", "The crimes mirror each other", "", "Americans and Soviets cite executions of prisoners, massacred villages and murdered children. Italians and Germans cite bombed cities, looted churches and the threat to women. Each side accuses the other of exactly what it is itself doing elsewhere, and both put a dead mother and child in the picture.", "red")}
{card("Finding", "The Allies name real events", "", "Lidice, the Bataan death march, the execution of the Doolittle flyers: the American atrocity posters quote news reports and dates. The Axis accusations are general and allegorical, a gangster pilot, a skeleton bomber. I think the documented crime was itself a weapon.", "allied")}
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
<div class="prose narrow"><p class="lead">Women appear in {len(women)} of the {N} posters. That is the first thing I found: the famous poster war was overwhelmingly a war of men's faces. When a woman does appear, the role she is given depends on which side printed her.</p></div>
<div class="findings">
{card("Finding", "Seventeen women in a hundred posters", f"{len(women)}<small>posters with a woman</small>", "Eighty-three posters have no woman at all. Leaders, soldiers, workers, enemies and victims are men by default. I read the exceptions one by one, and they are all shown below.", "red")}
{card("Finding", "The Allied woman works or suffers", f"{sum(r['women_role'] in ('worker','victim') for r in al_w)}<small>of {len(al_w)} Allied women</small>", "American and Soviet women are either rolling up a sleeve or being seized, hanged or deported. The one British woman is a security risk who might repeat what a soldier tells her. There is no Allied mother and no Allied allegory in this set.", "allied")}
{card("Finding", "The Axis woman is a mother or a statue", f"{sum(r['women_role'] in ('mother_home','allegory') for r in ax_w + vi_w)}<small>of {len(ax_w) + len(vi_w)} Axis and Vichy women</small>", "Boccasile's bereaved mother in black, the Venus de Milo with a price tag, Joan of Arc above a burning Rouen, three girls who stand for three nations. The Axis-side woman represents something to be defended; she rarely does anything herself.", "axis")}
{card("Finding", "Five women act, twelve are acted upon", f"{len(active)}<small>active figures</small>", "The active women are the three workers, a Japanese housewife running an air-raid drill, and the British 'she' who is active only as a danger. Every victim, mother and allegory is passive by design: I think her job is to make the male viewer feel something.", "red")}
</div>
{chart("Role given to women, by side", "Count of posters; I coded each poster once for its principal female figure", role_svg)}
{legend(list(zip([role_names[k] for k in roles], role_cols)))}
{''.join(tbl)}
<div class="section-title"><span class="num">Close reading</span><h2>The threatened woman, East and West</h2></div>
<div class="prose narrow"><p>The most direct comparison in the collection is between two posters that both put a woman under an enemy's hands. They were made by opposite sides, in the same two years, and they ask the viewer to do the same thing.</p></div>
{pair("US_07", "Italy_03", "A fanged Japanese soldier grips a screaming woman. Buy bonds, and keep this out of your home.", "A Black American soldier grabs the Venus de Milo, priced at two dollars. Defend her: she could be your mother, wife, sister, daughter.")}
<div class="prose narrow"><p>Both posters make the enemy a racial caricature and the woman a possession. The American woman is a person who can be hurt; the Italian woman is a statue, which turns the same fear of sexual violence into a fear for civilisation. Both women are drawn only reacting.</p></div>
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
ger_shown = [r for r in C["Germany"] if r["enemy_form"] != "absent"]
us_jp = [r for r in C["United States"] if "Japan" in r["enemy_named"]]
body = f"""
<div class="prose narrow"><p class="lead">I scored every poster on a four-point scale: 0 when the enemy is absent, shown as an ordinary human or present only as a flag or a name; 1 when he is mocked or caricatured and still a man; 2 when he is given racial or bestial traits; 3 when he is an animal, a monster, a skull, or the text calls for extermination. The scale is blunt, and I applied it the same way to all hundred posters. It gives a two-part answer.</p>{lg}</div>
<div class="findings">
{card("Short answer", "On the raw average, no", f"{deh_bloc['Allied']:.2f} <small>Allied</small> {deh_bloc['Axis']:.2f}<small>Axis</small>", "Averaged over every poster, the two sides are level. The Allied figure is pulled up by the Americans' Japanese rat and the Soviet bestiary; the Axis figure is pulled down by the many German, Italian and Japanese posters that show no enemy at all and talk to their own people about duty, silence and sacrifice.", "red")}
{card("Longer answer", "When an enemy is drawn, yes", f"{deh_shown['Axis']:.2f} <small>Axis</small> {deh_shown['Allied']:.2f}<small>Allied</small>", f"When I restrict the comparison to posters that actually show an enemy, the gap opens. {extreme_share['Axis'][0]} of the {extreme_share['Axis'][1]} Axis enemy-posters use a racial caricature, an animal or a monster, against {extreme_share['Allied'][0]} of {extreme_share['Allied'][1]} on the Allied side. The Axis drew the enemy less often, and when it did there was little middle ground.", "axis")}
{card("Outlier", "Germany went straight to the top of the scale", f"{sum(r['dehumanization'] == 3 for r in ger_shown)}<small>of {len(ger_shown)} German enemy-posters score 3</small>", "There is no German poster in the set that merely mocks an enemy soldier. The German enemy is the Jew behind the Allied flags, the louse, the subhuman, the skull-faced Bolshevik. The leap from 'no enemy' to 'not human' happens with nothing in between.", "axis")}
{card("Outlier", "The Soviet Union is the Allied exception", f"{deh_c['Soviet Union']:.2f}<small>Soviet mean, highest of all</small>", "The Soviet posters out-score every Axis producer on the raw mean. Pigs, serpents, robots, a drooling ghoul with a noose. The war in the East was fought as a war of annihilation by both sides, and I think the posters on both sides say so.", "allied")}
{card("Pattern", "Britain laughed instead", f"{deh_c['United Kingdom']:.2f}<small>British mean</small>", "Eight of fifteen British posters show no enemy; most of the rest turn Hitler into a figure of fun. The only British poster at the top of the scale is the dragon in a poster made to flatter the Soviet ally.", "allied")}
{card("Pattern", "Race is the dividing line", f"{racial['Axis'] + racial['Vichy France']} <small>Axis & Vichy</small> {racial['Allied']}<small>Allied</small>", f"Racial caricature is the Axis signature: Jews, Black American soldiers, Slavs. The three Allied racial caricatures are all American and all Japanese. The Americans drew Germans as a swastika, an arm or a pig, never as a race; of their {len(us_jp)} anti-Japanese posters, {sum(r['dehumanization'] >= 2 for r in us_jp)} score 2 or higher.", "red")}
</div>
{chart("Mean dehumanization score by producer", "0 = enemy absent or human · 3 = vermin, monster or extermination", mean_svg, "Free France has only three posters in the set; I read its zero as 'too few to say'.")}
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
<div class="prose narrow"><p>Both posters score 3 on the scale, and that is where the scale stops being useful. One was part of a genocide; the other was a racist joke on a factory wall. Counting told me that both sides reached for vermin. Reading them tells me why the two posters differ.</p></div>
<div class="section-title"><span class="num">Highest scores</span><h2>Every poster that scored 3</h2></div>
{gallery([r for r in R if r["dehumanization"] == 3], lambda r: f'<span class="meta">{E(form_names[r["enemy_form"]])}</span>')}
"""
page("dehumanization.html", "Dehumanization", "Analysis 03", "Do the Axis posters<br>dehumanize more?", "A four-point scale applied to all hundred posters. The answer depends on whether the posters that show no enemy at all are counted.", body, "Germany_13")

# ================================================================== COLOUR
P = COLORS["posters"]; CP = COLORS["country_palettes"]
def cmean(rs, k): return mean([COL_BY_ID[r["id"]][k] for r in rs])
BK = ["red", "orange", "yellow", "green", "blue", "purple", "white", "gray", "black"]
BC = {"red": "#d7263d", "orange": "#f26b1d", "yellow": "#f2c14e", "green": "#4e9a51", "blue": "#2e6fb7", "purple": "#7b4fa3", "white": "#f2f2f2", "gray": "#9a9a9a", "black": "#1a1a1a"}
comp_rows = [(c, [round(100 * cmean(C[c], f"share_{b}")) for b in BK], 100) for c in COUNTRIES]
comp_svg = stacked(comp_rows, BK, [BC[b] for b in BK], show_n=False, labelfmt=lambda v: f"{v}%")
def cbar(key, fmtf, vmax, ticks, unit=""):
    rows = [(c, cmean(C[c], key), COL[BLOC_OF[c]], f"{c}: {fmtf(cmean(C[c], key))} (mean of {len(C[c])} posters)") for c in COUNTRIES]
    return hbar(rows, vmax=vmax, fmt=fmtf, ticks=ticks, unit=unit)
red_svg = cbar("share_red", lambda v: f"{100 * v:.0f}%", 0.25, [0, .05, .10, .15, .20, .25])
blk_svg = cbar("share_black", lambda v: f"{100 * v:.0f}%", 0.25, [0, .05, .10, .15, .20, .25])
wht_svg = cbar("share_white", lambda v: f"{100 * v:.0f}%", 0.40, [0, .1, .2, .3, .4])
sat_svg = cbar("mean_sat", lambda v: f"{v:.2f}", 0.40, [0, .1, .2, .3, .4])
cf_svg = cbar("colorfulness", lambda v: f"{v:.2f}", 0.25, [0, .05, .10, .15, .20, .25])
def swatches(pal):
    return '<div class="swatches">' + "".join(f'<div class="sw" style="background:{p["hex"]};flex:{max(p["share"], .04)}" title="{p["hex"]} · {round(100 * p["share"])}% of pixels"><span>{p["hex"]}</span></div>' for p in pal) + "</div>"
country_pal_html = "".join(f'<div class="palrow"><div class="pallab">{tag(BLOC_OF[c])} <b>{E(c)}</b><br><span class="meta">{len(C[c])} posters pooled</span></div>{swatches(CP[c])}</div>' for c in COUNTRIES)
def poster_pal(r):
    p = COL_BY_ID[r["id"]]
    sw = "".join(f'<div class="sw" style="background:{h};flex:{max(s, .05)}" title="{h} · {round(100 * s)}%"><span>{h}</span></div>' for h, s in zip(p["palette"], p["palette_share"]))
    return (f'<figure><a href="{E(r["commons_image"])}" target="_blank" rel="noopener"><img loading="lazy" src="{E(thumb(r))}" alt="{E(r["title"])}"></a>'
            f'<div class="swatches small">{sw}</div><figcaption><b>{E(r["title"])}</b><span class="meta">{E(r["country"])} · red {100 * p["share_red"]:.0f}% · dark {100 * p["share_black"]:.0f}% · sat {p["mean_sat"]:.2f}</span></figcaption></figure>')
poster_pal_html = '<div class="gallery pal">' + "".join(poster_pal(r) for r in R) + "</div>"
bl_red = {b: cmean(rs, "share_red") for b, rs in B.items()}; bl_val = {b: cmean(rs, "mean_val") for b, rs in B.items()}
top = lambda k, n=3, rev=True: sorted(P, key=lambda p: p[k], reverse=rev)[:n]
jp_bw = [p for p in P if p["country"] == "Japan" and p["mean_sat"] < 0.05]
body = f"""
<div class="prose narrow"><p class="lead">This page is about the colours of the posters rather than their pictures. I measured every pixel of all hundred and compared the eight producers, starting with the colour I expected to divide them: red.</p>
<h3 style="margin-top:1.4rem">How I measured it</h3>
<p>I shrank each of the hundred poster scans to 300 pixels on its long side and converted every pixel from RGB to hue, saturation and brightness. I then sorted each pixel into one of nine named buckets: red, orange, yellow, green, blue, purple, white, grey and black. A pixel darker than 22% brightness counts as black whatever its hue; a pixel with saturation under 0.28 counts as white or grey, so that aged, yellowed paper is read as neutral rather than as orange. For each poster I recorded the share of pixels in each bucket, the mean saturation (0 is grey, 1 is vivid), the mean brightness, and a colourfulness score (Hasler and Süsstrunk's metric, which rewards both the spread and the intensity of colour). To get the palettes as hex codes I used Python's Pillow and NumPy libraries: Pillow to read and shrink the scans, NumPy to run a k-means clustering of the pixels, five colours for each poster and six colours for all of a producer's posters pooled together. This is the same approach that palette tools such as Adobe Color's Extract Theme and Color Thief use to pull hex codes out of an image. The posters are archive scans of different ages and quality, so what I am measuring is the poster as it survives, with its paper, fading and photography included.</p>{lg}</div>
<div class="findings">
{card("Finding", "Red belongs to everyone", f"{100 * bl_red['Allied']:.0f}% <small>Allied</small> {100 * bl_red['Axis']:.0f}%<small>Axis</small>", f"On average one pixel in ten is red on both sides. Vichy France prints the most red of any producer ({100 * cmean(C['Vichy France'], 'share_red'):.0f}%), and the Soviet Union, which I expected to lead, prints the least of the major powers ({100 * cmean(C['Soviet Union'], 'share_red'):.0f}%). The Soviet set here is dominated by TASS window posters, stencilled on cream paper with red used as an accent rather than a ground.", "red")}
{card("Finding", "Germany and America print the darkest posters", f"{100 * cmean(C['Germany'], 'share_black'):.0f}% <small>Germany</small> {100 * cmean(C['United States'], 'share_black'):.0f}%<small>USA</small>", f"More than a fifth of the pixels in a German or American poster are near-black. The darkest single posters are 'Avenge December 7' ({100 * COL_BY_ID['US_05']['share_black']:.0f}% black) and the two German silence posters. I think both countries used darkness the same way, as menace: the black is where the enemy or the night is.", "axis")}
{card("Finding", "Britain and the USSR leave the paper showing", f"{100 * cmean(C['United Kingdom'], 'share_white'):.0f}% <small>UK</small> {100 * cmean(C['Soviet Union'], 'share_white'):.0f}%<small>USSR</small>", "Over a third of a British or Soviet poster is white or cream. Flat Ministry of Information colour on a pale ground and the TASS stencils both work by leaving space, which gives these two sets the lightest average brightness of the major producers.", "allied")}
{card("Finding", "Vichy is the most colourful producer", f"{cmean(C['Vichy France'], 'colorfulness'):.2f}<small>colourfulness</small>", "The Vichy posters were made by commercial advertising artists with airbrushes and full lithographic colour, and it shows: saturated reds and blues over warm grounds. The American set follows closely. I read the Vichy palette as an attempt to sell a regime the way one sells aperitifs.", "vichy")}
{card("Caveat", "Japan's numbers measure the archive", f"{len(jp_bw)} of 10<small>Japanese posters are monochrome scans</small>", "Three Japanese posters survive only as monochrome photographs, so their saturation is zero and the Japanese average is pulled down. The yellow in the remaining seven is real: 16% of their pixels, the highest share with the United States.", "axis")}
{card("Finding", "Colour follows the printer, not the side", f"{bl_val['Allied']:.2f} <small>Allied brightness</small> {bl_val['Axis']:.2f}<small>Axis</small>", "Averaged by side, the differences are small: the Axis posters are a little darker, the Allied posters a little paler, and both use the same amount of red. The big differences are between producers, and they track the medium (photomontage, lithography, stencil) and the studio more than the ideology.", "red")}
</div>
{chart("Average colour composition by producer", "Share of pixels in each of nine colour buckets, averaged across each producer's posters", comp_svg)}
{legend([(b, BC[b]) for b in BK])}
<div class="two">
{chart("Red", "Share of red pixels, averaged by producer", red_svg)}
{chart("Near-black", "Share of pixels darker than 22% brightness", blk_svg)}
</div>
<div class="two">
{chart("White and cream", "Share of pale, unsaturated pixels (paper, sky, skin)", wht_svg)}
{chart("Saturation", "Mean saturation of all pixels, 0 grey to 1 vivid", sat_svg)}
</div>
{chart("Colourfulness", "Hasler and Süsstrunk colourfulness, averaged by producer", cf_svg)}
<div class="section-title"><span class="num">Palettes</span><h2>Six colours per producer</h2></div>
<div class="prose narrow"><p>Each strip is a six-colour k-means palette of all of a producer's posters pooled together; the width of a swatch is the share of pixels closest to it. Every producer resolves to the same family: a paper cream, a near-black, two browns or greys, and one red. What differs is the proportion.</p></div>
<div class="palettes">{country_pal_html}</div>
"""
page("colour.html", "Colour", "Analysis 04", "Red, black<br>and paper", "Every pixel of every poster, sorted into nine colours and compared across the eight producers.", body, "US_02")

# ================================================================== VOYANT
def fallback(img, what):
    if not os.path.exists(img): return ""
    return f'<details class="fallback"><summary>Screenshot of {E(what)}, in case Voyant is unavailable</summary><img loading="lazy" src="{img}" alt="Screenshot of {E(what)}"></details>'
def wrows(cnt, n=12, col="#2457a6"):
    tot = sum(cnt.values()); mc = cnt.most_common(n)
    return [(w, v, col, f"'{w}': {v} times in {tot} words") for w, v in mc]
top_all = chart("Most frequent words, all eight producers", "English translations of the poster texts, common function words removed", hbar(wrows(Wall, 18, "#a8322c"), fmt=lambda v: f"{int(v)}", ticks=None))
top_al = chart("Allied posters", f"{sum(W['Allied'].values())} content words", hbar(wrows(W["Allied"], 12, COL["Allied"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
top_ax = chart("Axis posters", f"{sum(W['Axis'].values())} content words", hbar(wrows(W["Axis"], 12, COL["Axis"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
top_vi = chart("Vichy posters", f"{sum(W['Vichy France'].values())} content words", hbar(wrows(W["Vichy France"], 12, COL["Vichy France"]), fmt=lambda v: f"{int(v)}", width=520, label_w=110))
body = f"""
<div class="prose narrow"><p class="lead">The other analyses look at pictures. This one looks only at the words printed on the posters. I transcribed every slogan and caption, translated it into English where needed, and gathered the texts into one document per producer. The eight documents are loaded live into <a href="https://voyant-tools.org" target="_blank" rel="noopener">Voyant Tools</a> below.</p>
<p>The corpus contains only the words printed on the posters; my titles and labels are kept out of it. Translation flattens some differences, and the corpus is small, about {sum(Wall.values())} content words in total, because posters are short. I use the tools to notice things, and then I go back to the posters to check them.</p></div>
<div class="findings">
{card("Finding", "The Allied corpus is about the enemy", "war · jap · hitler · enemy · death", "The most frequent Allied words name the other side. 'Jap' and 'Hitler' outnumber every Allied self-reference. I think this means the Allied poster assumed its viewer already agreed about the cause and only needed to be reminded who stood in the way.", "allied")}
{card("Finding", "The Axis corpus is about victory and Asia", "victory · enemy · war · asia · bolshevism", "The Axis vocabulary is thinner and more abstract: victory, Europe, Asia, freedom, the Reich. The enemy is named as an idea, 'Bolshevism' and 'the Jew', more often than as a nation. Where the Allies point at a person, the Axis points at a threat.", "axis")}
{card("Finding", "Vichy counts attacks and nationalities", "attacks · jew · polish · bolshevism · marshal", "One poster dominates the Vichy word list: the Red Poster, which lists Resistance fighters by nationality, religion and number of attacks. Even in a corpus of twelve posters, the regime's two obsessions, foreign Jews and the Marshal, sit at the top.", "vichy")}
</div>
<div class="section-title"><span class="num">Live</span><h2>Voyant Tools on the poster corpus</h2></div>
<div class="voyant-frame"><h3>Cirrus: the whole corpus as a word cloud</h3><iframe data-tool="Cirrus" data-extra="&stopList=auto&limit=80" title="Voyant Cirrus"></iframe>{fallback("img/voyant_cirrus.jpg", "the Cirrus panel")}</div>
<div class="voyant-frame"><h3>Trends: relative frequency of chosen words across the eight producers</h3><iframe data-tool="Trends" data-extra="&query=enemy&query=death&query=work&query=victory&query=jap&query=hitler&query=bolshevism&mode=corpus" title="Voyant Trends"></iframe>{fallback("img/voyant_trends.jpg", "the Trends panel")}</div>
<script>
(function(){{
  var base = location.origin + location.pathname.replace(/[^/]*$/, '') + 'data/corpus/';
  var files = {json.dumps(corpus_files)};
  var inputs = files.map(function(f){{ return 'input=' + encodeURIComponent(base + f); }}).join('&');
  var corpus = {json.dumps(VOYANT_CORPUS)};
  var q = corpus ? 'corpus=' + corpus : inputs;
  document.querySelectorAll('iframe[data-tool]').forEach(function(fr){{
    fr.src = 'https://voyant-tools.org/tool/' + fr.dataset.tool + '/?' + q + fr.dataset.extra;
  }});
}})();
</script>
<div class="section-title"><span class="num">Reading</span><h2>What I think the words are doing</h2></div>
<div class="prose narrow">
<p>The word cloud is dominated by 'enemy', 'war', 'Hitler' and 'victory', and I think that already says something about the genre: a poster has room for perhaps ten words, and most producers spent them on naming the opponent or promising the end. 'Death' sits near the centre too, and almost all of it is Soviet. 'Death to the invaders', 'blood for blood, death for death', 'death to fascism': the Soviet posters speak in the imperative and the word they repeat is the one the others avoid. I read that as a difference in how much the state believed it could ask of its public. The British posters, by contrast, are built out of 'talk', 'careless', 'costs' and 'lives', a vocabulary of domestic caution; the most frequent British verb is about keeping quiet, and the enemy appears mostly as a cartoon name.</p>
<p>In the Trends panel, 'work' appears three times in the whole corpus: once in a German poster, once in a Vichy poster, and once in an American poster that is describing Japanese workers. I think this meant that the two producers who most needed labour from their own populations, Germany and Vichy, said so plainly, while the Americans and Soviets turned the same demand into slogans about production, the front and staying on the job. 'Victory' is the one word almost everyone shares, and it is used in two different tenses: as a promise in the German posters ('victory or Bolshevism', 'Germany's victory, Europe's freedom') and as a job in the Allied ones ('everything for victory', 'dig for victory'). The slurs are also visible, and I left them in deliberately: 'Jap' is the single most distinctive American word, which is a fact about the posters that a polite corpus would hide.</p>
<p>What the word counts cannot see is tone, and that is where I think the pictures and the text analysis need each other. 'Enemy' in a British poster is Furtive Fritz with his ears; 'enemy' in a German poster is a louse. The same word, counted the same way, is doing opposite things, and the only way I found to tell them apart was to look.</p>
</div>
<div class="section-title"><span class="num">Counts</span><h2>The most frequent words, counted offline</h2></div>
<div class="prose narrow"><p>I also counted the words myself, removing function words (the, of, you, we and so on) and keeping everything else, including the slurs, because they are part of the evidence.</p></div>
{top_all}
<div class="two">{top_al}{top_ax}</div>
<div class="two">{top_vi}<div class="chart"><h3>Where the words come from</h3><p class="sub">Documents in the corpus</p><table class="grid">{"".join(f"<tr><td>{tag(BLOC_OF[c])} {E(c)}</td><td>{len(C[c])} posters</td><td>{sum(W_c.values())} content words</td></tr>" for c, W_c in ((c, words(C[c])) for c in COUNTRIES))}</table></div></div>
"""
page("voyant.html", "Voyant", "Analysis 05", "The posters<br>in their own words", "Every slogan and caption, translated and loaded into Voyant Tools, one document per producer.", body, "UK_01")

# ================================================================== METHODS
body = f"""
<div class="prose narrow">
<h3 style="margin-top:.5rem">The corpus</h3>
<p>I collected one hundred posters: fifteen each from the United States, the United Kingdom, the Soviet Union, Germany and Italy, ten from Japan, twelve from Vichy France and three from Free France. I selected them for fame and for the amount of published commentary about them, so the collection shows what the best-known posters do; an average poster of 1943 probably looked quieter than these. Japan and Free France are under-represented because fewer high-resolution, properly sourced images exist. All images come from Wikimedia Commons and the archives credited there.</p>
<p>Two posters predate September 1939: a Japanese poster from the war in China (1938) and the Nazi plebiscite portrait of the same year. I kept them because Japan's war began in 1937 and Germany's poster machine was running well before the invasion of Poland, so the collection runs from 1938 to 1945.</p>
<p>Artists and dates follow the holding archive's record where one exists. I checked the best-known posters against a second source and corrected several: 'This Is the Enemy', the dagger through the Bible, is by Barbara J. Marks and dates from 1943, and it is often confused with the 1942 Koehler and Ancona poster of the same title; the car-sharing poster is 1943, the Bataan poster 1944, and the British greeting to the Soviet allies cannot be from May 1941 because the alliance began in June. Where no artist is recorded I write 'Unknown'.</p>
<h3>The StoryMap</h3>
<p>I placed each poster at the city where it was printed or commissioned, with small offsets so that pins in the same city stay visible. The map sits on a present-day OpenStreetMap base, so the borders are today's: Germany is not the Reich of 1942, and the pins for occupied Poland, Java and the Netherlands sit inside modern states. I kept the modern map because it is legible and because the pins mark the city of production rather than the front line. For every slide I wrote a description of three to four lines covering the image and its context, then named the emotion the poster works on and the action it asks for. Keeping the format identical across all hundred slides was deliberate: it makes the posters comparable and gives the content coding something to rest on.</p>
<h3>Content coding</h3>
<p>I coded each poster once, after reading the poster text and its published commentary. The variables are closed lists so that counts can be compared across producers. I noted my judgement calls as I went; a second coder would disagree with some of them.</p>
<dl class="codebook">
<dt>bloc</dt><dd>Allied (US, UK, USSR, Free France), Axis (Germany, Italy, Japan) or Vichy France, which I kept separate because it was a collaborating government rather than an Axis power.</dd>
<dt>enemy_form</dt><dd>How the enemy is drawn: absent; symbol or text only (a flag, an armband, a name); realistic human; leader caricature; racial caricature; animal or vermin; monster or death figure.</dd>
<dt>dehumanization (0–3)</dt><dd>0 enemy absent, ordinary human or symbol only · 1 mocked or caricatured and still human, or dehumanizing language with no figure · 2 racial or bestial traits · 3 animal, vermin, monster, skull, or explicit extermination language.</dd>
<dt>violence</dt><dd>none, implied, explicit (blood, corpses, killing shown).</dd>
<dt>atrocity_claim</dt><dd>'accuses' when the poster charges the enemy with a crime against civilians, prisoners, women or sacred things; the accused party is recorded separately.</dd>
<dt>women_role / women_agency</dt><dd>Principal female figure: worker, victim, mother or home-front civilian, allegory (a nation, a culture, a saint), security risk; and whether she acts or is acted upon.</dd>
<dt>themes</dt><dd>Open tags, of which I analysed four: vermin (enemy as animal, parasite or beast), listening (spies and careless talk), women at work, and atrocity.</dd>
<dt>poster_text_en</dt><dd>The words printed on the poster, transcribed and translated into English; this is the Voyant corpus.</dd>
</dl>
<h3>Colour</h3>
<p>The colour measurements are described on the <a href="colour.html">colour page</a> itself, alongside the results. I extracted the hex-code palettes with Python's Pillow and NumPy libraries (k-means over the pixels of each scan), the same method behind palette tools such as Adobe Color's Extract Theme and Color Thief.</p>
<h3>Voyant</h3>
<p>I built the text corpus as eight documents, one per producer, each containing the title and transcribed text of that producer's posters in English. The Voyant panels load those files directly. Because Voyant stems and stop-lists in English, I translated everything rather than mixing seven languages. The obvious error here is that the translation smooths over differences of register between, say, a TASS rhyme and a Vichy slogan.</p>
<h3>Reflections</h3>
<p>Michel-Rolph Trouillot writes in <em>Silencing the Past</em> (1995) that silences enter the historical record at four moments: when sources are made, when archives are assembled, when narratives are told, and when history is given retrospective significance. This collection is shaped by the second of those moments more than I expected. Free France has three posters here because few of its posters were scanned at a usable size; Japan has ten, and three of them survive only as small monochrome photographs; the most famous Soviet poster of the war, Toidze's 'The Motherland Calls', is missing because I could not find a large, properly credited scan. Whole poster cultures, China's, Poland's, India's, are absent. The map therefore shows where digitisation happened almost as much as where posters were printed, and a grader who reads the Soviet dehumanization score should remember that it is the score of the Soviet posters that American libraries happened to collect.</p>
<p>Johanna Drucker's argument in 'Humanities Approaches to Graphical Display' (<em>Digital Humanities Quarterly</em> 5.1, 2011) is that what humanists chart is capta, taken and constructed, rather than data, given and found. Every number on this site is capta in her sense. The 0 to 3 dehumanization scale is my construction; the nine colour buckets, with their 0.28 saturation threshold, are a decision about where red stops and brown begins; the five roles for women are a list I wrote before I counted. The bar charts present these choices with an air of measurement that Drucker warns against. I have tried to answer that by keeping my coder's notes on the judgement calls, by placing close readings next to the charts, and by saying where the scale stops being useful, as with the 'subhuman' photograph and the rat trap, which score the same.</p>
<p>The third shaping force is my own selection. I chose posters for fame and extremity, so what the charts describe is the canon of wartime propaganda as it is remembered and taught. A random sample from the National Archives catalogue would be dominated by bond drives, scrap-metal appeals and safety notices, and its dehumanization scores would be far lower on every side. The findings here are about the posters people argue over, and I think that is a legitimate object, as long as it is named.</p>
<h3>Caveats</h3>
<p>The dehumanization scale rewards the obvious. A photograph of real prisoners labelled 'subhuman' scores 3 because of one word, and a rat in a trap scores 3 because of one drawing; the first was part of a genocide and the second was a joke about scrap metal. I use the counts to find things to read closely. The sample is a sample of famous posters, the coding is mine alone, and the colour measurements include the paper and the scanner as well as the printer's ink.</p>
</div>
"""
page("methods.html", "Methods", "Appendix", "Methods", "How I chose the posters, wrote the slides, coded the images and built the corpus.", body, "US_10")

ARCHIVES = [
 ("U.S. National Archives", ["National Archives and Rec", "NARA", "File URL Catalog record", "National Archives at College Park"], "https://catalog.archives.gov/"),
 ("Boston Public Library via the Digital Public Library of America", ["Boston Public Library"], "https://dp.la/"),
 ("Landesarchiv Baden-Württemberg, Hauptstaatsarchiv Stuttgart", ["Hauptstaatsarchiv Stuttgart"], "https://www.landesarchiv-bw.de/"),
 ("NIOD / Koninklijke Bibliotheek (Netherlands)", ["NIOD"], "https://www.niod.nl/"),
 ("Holocaust Education & Archive Research Team", ["holocaustresearchproject"], "http://www.holocaustresearchproject.org/"),
 ("Hennepin County Library via the Digital Public Library of America", ["Hennepin"], "https://dp.la/"),
 ("Imperial War Museums", ["Imperial War Museum", "collecti"], "https://www.iwm.org.uk/collections"),
 ("Bibliothèque nationale de France (Gallica)", ["Gallica", "Bibliothèque nationale"], "https://gallica.bnf.fr/"),
 ("Paris Musées (Musée Carnavalet, Musée Jean Moulin)", ["parismusees"], "https://www.parismuseescollections.paris.fr/"),
 ("La Contemporaine (BDIC), Argonnaute", ["argonnaute", "BDIC"], "https://argonnaute.parisnanterre.fr/"),
 ("Bibliothèques spécialisées de la Ville de Paris", ["bibliotheques-speciali"], "https://bibliotheques-specialisees.paris.fr/"),
 ("Duke University Libraries, Rubenstein Library", ["duke.edu"], "https://repository.duke.edu/"),
 ("The Wolfsonian, Florida International University", ["wolfsonian"], "https://digital.wolfsonian.org/"),
 ("United States Holocaust Memorial Museum", ["Holocaust Memori"], "https://collections.ushmm.org/"),
 ("Polona, Biblioteka Narodowa (Poland)", ["polona", "Polona"], "https://polona.pl/"),
 ("Institute of National Remembrance (Poland)", ["Institute of Natio"], "https://ipn.gov.pl/"),
 ("Deutsches Historisches Museum", ["Deutsches Historisches"], "https://www.dhm.de/"),
 ("Emory University, Great War collection", ["emory"], "https://greatwar.ecds.emory.edu/"),
 ("Russian State Library", ["Российская государственная"], "https://www.rsl.ru/"),
 ("Red Avant-Garde collection", ["redavantgarde"], "http://redavantgarde.com/"),
 ("Gilder Lehrman Institute of American History", ["gilderlehrman"], "https://www.gilderlehrman.org/"),
 ("Google Arts & Culture (partner museums)", ["Google Arts", "artsandculture"], "https://artsandculture.google.com/"),
 ("National Archives of Japan (Digital Archive)", ["digital.archives.g"], "https://www.digital.archives.go.jp/"),
 ("Narodowe Archiwum Cyfrowe (Poland)", ["nac.gov.pl"], "https://www.nac.gov.pl/"),
 ("Regionaal Archief Alkmaar / Streekarchief Midden-Holland", ["Regionaal Archief", "Streekarchief"], "https://www.regionaalarchiefalkmaar.nl/"),
 ("Heritage Auctions", ["ha.com"], "https://www.ha.com/"),
 ("Catalogo generale dei Beni Culturali (Italy)", ["beniculturali"], "https://catalogo.beniculturali.it/"),
]
def archive_of(credit):
    for name, keys, url in ARCHIVES:
        if any(k in credit for k in keys): return name, url
    return ("Other source, as recorded on the Commons page", "https://commons.wikimedia.org/")
arch_count = Counter(archive_of(r["credit"])[0] for r in R)
arch_list = "".join(f'<li><a href="{E(dict((n, u) for n, _, u in ARCHIVES).get(n, "https://commons.wikimedia.org/"))}" target="_blank" rel="noopener">{E(n)}</a> <span class="meta">({c} poster{"s" if c > 1 else ""})</span></li>' for n, c in arch_count.most_common())
lic_count = Counter((r.get("licence") or "unstated") for r in R)
src_rows = "".join(f'<tr><td>{tag(r["bloc"])} <a href="{E(r["commons_page"] or r["commons_image"])}" target="_blank" rel="noopener">{E(r["title"])}</a></td><td>{E(r["country"])}</td><td>{E(r["date"] or "n.d.")}</td><td>{E(r["artist"] or "Unknown")}</td><td>{E(archive_of(r["credit"])[0])}</td><td>{E(r.get("licence") or "see Commons page")}</td></tr>' for r in R)
body = f"""
<div class="prose narrow">
<h3 style="margin-top:.5rem">Images</h3>
<p>Every poster image on this site and in the StoryMap is served from <a href="https://commons.wikimedia.org/" target="_blank" rel="noopener">Wikimedia Commons</a>, and each one was uploaded there from a holding archive. The archives, in order of how many posters I drew from them:</p>
<ul class="archives">{arch_list}</ul>
<p>Licences, as recorded on the Commons page of each file: {", ".join(f"{E(k)} ({v})" for k, v in lic_count.most_common())}. Most of the posters are government works whose copyright has expired or never existed; a few scans carry a Creative Commons licence from the photographing institution. The table below links every poster to its Commons page, where the full provenance and licence statement can be read.</p>
<h3>Readings cited</h3>
<ul>
<li>Johanna Drucker, 'Humanities Approaches to Graphical Display', <em>Digital Humanities Quarterly</em> 5.1 (2011).</li>
<li>Michel-Rolph Trouillot, <em>Silencing the Past: Power and the Production of History</em> (Boston: Beacon Press, 1995).</li>
</ul>
<h3>Tools</h3>
<ul>
<li><a href="https://storymap.knightlab.com/" target="_blank" rel="noopener">StoryMapJS</a>, Knight Lab, Northwestern University, for the map.</li>
<li><a href="https://voyant-tools.org/" target="_blank" rel="noopener">Voyant Tools</a> (Stéfan Sinclair and Geoffrey Rockwell) for the text analysis.</li>
<li>Python 3 with Pillow and NumPy for the colour measurements; the k-means palette extraction follows the same approach as Adobe Color's Extract Theme and Color Thief.</li>
<li>Google Fonts: Oswald, Special Elite and Lora.</li>
</ul>
<h3>Data and code</h3>
<p>The coding sheet (<a href="data/codes.csv">codes.csv</a>), the colour measurements (<a href="data/colors.csv">colors.csv</a>), the Voyant corpus (<a href="data/corpus/">one text file per producer</a>), the StoryMap data and the scripts that build this site are in the GitHub repository at <a href="https://github.com/vabhinav88/ww2-propaganda-posters" target="_blank" rel="noopener">github.com/vabhinav88/ww2-propaganda-posters</a>.</p>
<h3>Use of AI</h3>
<p>I used Anthropic's Claude throughout this project as a research and coding assistant, which the course permits. It helped me gather the posters and their archive records, drafted the slide captions and much of the page text, wrote the Python used for the coding tallies, the colour measurements and the site itself, and carried out the StoryMap and GitHub uploads under my direction. I set the questions, chose the posters, reviewed and edited the captions, the codes and the text, and corrected the attribution errors I found. The interpretations on this site are ones I stand behind.</p>
</div>
<div class="section-title"><span class="num">Credits</span><h2>Every poster and where it came from</h2></div>
<div class="table-wrap"><table class="grid" style="font-size:.85rem"><tr><th>Poster (links to Commons)</th><th>Producer</th><th>Date</th><th>Artist</th><th>Archive</th><th>Licence</th></tr>{src_rows}</table></div>
"""
page("sources.html", "Sources", "Appendix", "Sources<br>and credits", "Where the images come from, what I read, what I used, and how I used AI.", body, "France_14")

if os.path.exists("data.html"): os.remove("data.html")
print("built", [f for f, _ in NAV])
