# World War II Propaganda Posters

A COML 1650 digital humanities project: one hundred famous, extreme or much-analysed WWII propaganda posters from the United States, the United Kingdom, the Soviet Union, Free France, Germany, Italy, Japan and Vichy France, placed on a StoryMapJS map and analysed four ways.

**Live site:** https://vabhinav88.github.io/ww2-propaganda-posters/  
**Repository:** https://github.com/vabhinav88/ww2-propaganda-posters  
**StoryMap:** https://uploads.knightlab.com/storymapjs/c5d4dcd36d3ef2d8ed538fb461dd02b0/ww2-posters/index.html

The site is deployed by the "Deploy site to GitHub Pages" workflow on every push to `main`.

## What is here

| Path | Contents |
|---|---|
| `index.html` | About the project and the embedded StoryMap |
| `themes.html` | Four themes: vermin, listening/spies, women at work, atrocity claims |
| `women.html` | How depictions of women differ by producer |
| `dehumanization.html` | Do Axis posters dehumanize the enemy more? (0–3 scale) |
| `voyant.html` | Poster text analysed in Voyant Tools (live embeds + offline counts) |
| `data.html` | Codebook, caveats and the full coding table |
| `data/codes.csv`, `data/codes.json` | The coding sheet, one row per poster |
| `data/corpus/` | Poster texts in English, one file per producer, for Voyant |
| `data/storymap_export.json` | The StoryMap data |
| `build/codes_source.py` | The hand-written codes |
| `build/build_site.py` | Computes every number, draws every chart, writes the pages |

## Rebuild

```
python3 build/build_site.py
```

No dependencies beyond Python 3. Poster images are loaded from Wikimedia Commons, so the repository contains no image files.

## Method in one paragraph

Each poster was coded once for how the enemy is drawn (absent, symbol, realistic human, leader caricature, racial caricature, animal, monster), a 0–3 dehumanization score, violence, whether it accuses the enemy of an atrocity, the role and agency of any woman shown, and open theme tags. The poster texts were transcribed and translated into English to form a small Voyant corpus. The collection is a sample of famous posters, not a random sample, and the coding was done by one person; the coder's notes mark the judgement calls.
