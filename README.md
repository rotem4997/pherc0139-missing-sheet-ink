# Ink map of the untraced PHerc. 139 sheet

The official traces of PHerc. 139 skip a sheet between w045/w046 and w047. This repository holds an ink map of a 32 cm² candidate trace of that sheet, and the code that rebuilds it on a CPU.

The map shows rows of writing. Our main finding is a candidate **N** in the area marked `mid`. It repeats in two scans and in three ink models, one of them run by someone else on a separately built surface. It does not appear at that place in the official ink maps of w045, w046 and w047. **These are model outputs, not readings.** No papyrologist has examined them.

*Update, 23 December 2026: a few hours after this repository went public, AndreasHad published [an unrolling of the whole scroll with ink](https://github.com/AndreasHad04/pherc139-unrolled). It includes this sheet. We compared the two maps [below](#comparison-with-andreashads-unrolling). It supports the N in `mid` and the letter in `rho`, and it shows that the N near the top left edge is on the neighbouring sheet.*

![Full ink map](figures/full-map.png)

*Reader V3, scan 1. Orange: the two areas we tested further. Blue: approximate position of the strip that Interleaf had already published.*

## What is new, and what is not

We are not the first to find this sheet, to trace it, or to show ink on it.

| Item | Status | Credit |
|---|---|---|
| w046 largely repeats w045 | Already known | nerln ([villa #1547](https://github.com/ScrollPrize/villa/issues/1547)), EconLearn ([villa #3060](https://github.com/ScrollPrize/villa/issues/3060)) |
| An untraced sheet lies before w047 | Already known | mrluker ([villa #3076](https://github.com/ScrollPrize/villa/issues/3076)) |
| Candidate trace of the sheet | Already published, used here | andreaenea0 ([Scroll Layers](https://github.com/andreaenea0/scroll-layers)) |
| Ink on one strip, about 2% of the sheet | Already published | Jay Carter ([Interleaf](https://interleaf-papyrus.yjd9g65nvj.chatgpt.site/)) |
| Ink map of the whole candidate trace | First published here on 23 December 2026, as far as we could find | This repository |
| Letter shapes outside the published strip | First published here on 23 December 2026, as far as we could find | This repository |
| Traces and ink for all 108 turns, this sheet included | Published later the same day, separately | AndreasHad ([pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled)) |

We searched the villa issues, public repositories and the Vesuvius Challenge Discord. That search could have missed something. If you know of earlier work, please open an issue.

## Checks

![Two areas, three ways](figures/letters.png)

*Contrast is stretched separately in each panel, so brightness cannot be compared between panels.*

Correlation with the Reader V3 map of scan 1, after light smoothing for the first row:

| Check | `mid` | `rho` |
|---|---:|---:|
| Reader V3 on a second scan of the scroll | 0.77 | 0.58 |
| Reader V5 on scan 1 | 0.90 | 0.78 |

- In `mid`, the N repeats in all three. The sign before it changes shape, so we do not transcribe the group.
- `rho` is weaker in these checks. The letter is clear only in scan 1, and Reader V5 shows it much fainter. It is clear in AndreasHad's map, which uses scan 1 too.
- Against the official ink maps, both areas correlate near zero or below.
- As a pipeline control, our Reader V3 run on a part of w047 correlated 0.73 with the official w047 map.

![Our map beside the official maps](figures/official-comparison.jpg)

*Left part of our map (top left) beside the official ink maps, projected onto the same surface.*

### Comparison with AndreasHad's unrolling

[AndreasHad](https://github.com/AndreasHad04/pherc139-unrolled) built surfaces for all 108 turns of the scroll with an automatic method, separate from the trace we use, and ran the Studio ink model on them. We looked up his ink at every point of our trace.

![The same three areas in both maps](figures/andreashad-letters.png)

*Left: this map. Right: AndreasHad's Studio ink, projected onto our trace. Contrast is stretched separately in each panel.*

| Area | Correlation of the two ink maps | Same area against other places in his map, 99th percentile | His turn |
|---|---:|---:|---|
| `mid` | 0.89 | 0.34 | 44 |
| `rho` | 0.87 | 0.40 | 44 |
| Top left | 0.83 | 0.28 | 43 |

- The N in `mid` and the rho appear in both maps. The sign before the N differs again.
- At `mid` and `rho`, w045 and w046 lie on his turn 43 and w047 on turn 45. The letters are on turn 44, the sheet that the official traces skip.
- **The N near the top left edge is on another sheet.** It lies on turn 43. There w045 and w046 are on turn 42 and w047 is on turn 44. The same holds for most of the top left area, where the Interleaf strip is.
- Our trace covers more than one sheet: about 71% of it follows the main sheet and 21% the next sheet inwards. Do not read a line of text across the whole map.
- This is not full proof. Both maps use the same scan, and both models were trained on parts of this scroll.

### Does the trace jump between sheets?

We ran [OneSheet](https://github.com/praysimanjuntak/onesheet) v0.17.0 on the candidate trace. It cuts a trace wherever it probably switches sheet.

![Pieces after the OneSheet cut](figures/onesheet-pieces.png)

*Ink in white. Each colour is one piece, grey marks the smaller pieces, and dark red was cut away as uncertain.*

- The largest piece is about 14 of 35 cm². It holds the whole `mid` letter group and most of the rho, so there is no sign of a jump between them. The foot of the rho falls in a part that was cut away.
- The N near the top left edge lies on a different piece. The comparison above shows that it is on a different sheet.
- About a third of the trace was cut away, mostly along the top, the bottom and the right edge. Treat ink there with extra caution.
- OneSheet can miss jumps that climb slowly, so this check alone does not prove that a piece stays on one sheet.

## Limits

- Reader V3 and V5 share an author, and both were trained on other parts of this scroll. Their agreement is support, not independent proof.
- About 21% of the trace lies within 8 voxels (75 µm) of an official trace, and 48% within 12. We claim nothing new for those parts.
- The trace switches sheets in places. Its author describes it as an experimental proposal with no validated winding identity. For new work on this sheet, AndreasHad's turn 44 is the better surface.

## Run it

Tested with Python 3.13 on Linux. Needs git. No GPU. `setup` downloads the pinned code and weights; CT is fetched from the public bucket as needed.

```sh
pip install -r requirements.txt
python inkmap.py setup
python inkmap.py window mid               # under 2 minutes on 4 cores
python inkmap.py window rho --scan 2
python inkmap.py window mid --reader v5
python inkmap.py map --workers 4          # whole map; rerun to resume
```

`onesheet_check.py` repeats the sheet-jump check, and `compare_unrolled.py` the comparison with AndreasHad's unrolling. Their first lines give the steps.

`window` prints the correlation with the published map. For `window mid` it should be 1.00.

## Files

- `results/ink-map-v3-scan1.png`: the map, 0–255, 20 pixels per mesh node. Pixel (row, column) is mesh position (row / 20, column / 20).
- `results/mid-*.png`, `results/rho-*.png`: the test areas
- `results/onesheet-pieces.npy`: piece number of every mesh node, 0 where cut away
- `results/andreashad-studio-on-trace.png`: AndreasHad's Studio ink on our trace, 5 pixels per mesh node, inverted so that ink is bright
- `results/andreashad-turns-on-trace.png`: the number of his nearest turn at each of those pixels
- `mesh/`: the Scroll Layers candidate, unchanged, with its credits
- `figures/make.py`: rebuilds the first two figures

## Licences and credits

- Code (`inkmap.py`, `onesheet_check.py`, `compare_unrolled.py`, `figures/make.py`): [MIT](LICENSE).
- Mesh, maps and figures: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), because they derive from Vesuvius Challenge data under that licence. We resampled the CT along the mesh, ran the ink models, blended tiles and adjusted contrast.
- Ink models: [Reader V3](https://huggingface.co/domenicor046/reader-v3) (MIT) and [Reader V5](https://github.com/DomRusso2/reader-v5) by Domenico Russo. Neither is included here. Reader V5 weights are CC BY-NC 4.0.
- Surface and Reader V3 wrapper: [Scroll Layers](https://github.com/andreaenea0/scroll-layers) by andreaenea0.
- Unrolling and Studio ink used for comparison: [pherc139-unrolled](https://github.com/AndreasHad04/pherc139-unrolled) by AndreasHad (CC BY-NC 4.0). Its README credits the Studio model to Priyank Aranke and the winding model to Sean Johnson. We resampled and inverted the ink.
- Sheet-jump check: [OneSheet](https://github.com/praysimanjuntak/onesheet) by praysimanjuntak (MIT).
- Scans: Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. [Vesuvius Challenge](https://scrollprize.org/data#licenses).

Claude, an AI model by Anthropic, wrote the code, ran the analysis and drafted this page.
