# World War II Propaganda Posters

My COML 1650 digital humanities project: one hundred famous, extreme or much-analysed WWII propaganda posters from the United States, the United Kingdom, the Soviet Union, Free France, Germany, Italy, Japan and Vichy France, placed on a StoryMapJS map and analysed five ways.

**Live site:** https://vabhinav88.github.io/ww2-propaganda-posters/  
**StoryMap:** https://uploads.knightlab.com/storymapjs/c5d4dcd36d3ef2d8ed538fb461dd02b0/ww2-posters/index.html

## Pages

| Page | Contents |
|---|---|
| `index.html` | About the project and the embedded StoryMap |
| `themes.html` | Four themes: vermin, listening and spies, women at work, atrocity claims |
| `women.html` | How depictions of women differ by producer |
| `dehumanization.html` | Do Axis posters dehumanize the enemy more? A 0–3 scale |
| `colour.html` | Pixel-level colour analysis with per-poster and per-producer palettes |
| `voyant.html` | The poster texts in Voyant Tools, with my reading of the results |
| `methods.html` | How I chose the posters, wrote the slides, coded the images and built the corpus |

## Data and code

| Path | Contents |
|---|---|
| `data/codes.csv`, `data/codes.json` | My coding sheet, one row per poster |
| `data/colors.csv`, `data/colors.json` | Colour measurements and hex palettes per poster and per producer |
| `data/corpus/` | Poster texts in English, one file per producer |
| `data/storymap_export.json` | The StoryMap data |
| `build/codes_source.py` | The hand-written codes |
| `build/color_analysis.py` | The colour measurement script |
| `build/build_site.py` | Computes every number on the site and writes the pages |

Poster images are loaded from Wikimedia Commons; the repository contains no image files. The site is published with GitHub Pages through the workflow in `.github/workflows/pages.yml`.
