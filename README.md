# Ink map of the untraced PHerc. 139 sheet

The official traces of PHerc. 139 skip a sheet between w045/w046 and w047. This repository holds an ink map of a 32 cm² candidate trace of that sheet, and the code that rebuilds it on a CPU.

The map shows rows of writing. Our main finding is a candidate **N** in the area marked `mid`. It repeats in two scans and in two ink models, and it does not appear at that place in the official ink maps of w045, w046 and w047. **These are model outputs, not readings.** No papyrologist has examined them.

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
| Ink map of the whole candidate trace | New, as far as we could find | This repository |
| Letter shapes outside the published strip | New, as far as we could find | This repository |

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
- `rho` is weaker evidence. The letter is clear only in scan 1, and Reader V5 shows it much fainter.
- Against the official ink maps, both areas correlate near zero or below.
- As a pipeline control, our Reader V3 run on a part of w047 correlated 0.73 with the official w047 map.

![Our map beside the official maps](figures/official-comparison.jpg)

*Left part of our map (top left) beside the official ink maps, projected onto the same surface.*

### Does the trace jump between sheets?

We ran [OneSheet](https://github.com/praysimanjuntak/onesheet) v0.17.0 on the candidate trace. It cuts a trace wherever it probably switches sheet.

![Pieces after the OneSheet cut](figures/onesheet-pieces.png)

*Ink in white. Each colour is one piece, grey marks the smaller pieces, and dark red was cut away as uncertain.*

- The largest piece is about 14 of 35 cm². It holds the whole `mid` letter group and most of the rho, so there is no sign of a jump between them. The foot of the rho falls in a part that was cut away.
- The N near the top left edge lies on a different piece. We cannot say that it belongs to the same sheet as `mid`.
- About a third of the trace was cut away, mostly along the top, the bottom and the right edge. Treat ink there with extra caution.
- OneSheet can miss jumps that climb slowly. This supports the trace but does not prove it.

## Limits

- Reader V3 and V5 share an author, and both were trained on other parts of this scroll. Their agreement is support, not independent proof.
- About 21% of the trace lies within 8 voxels (75 µm) of an official trace, and 48% within 12. We claim nothing new for those parts.
- The trace may jump between sheets in places. Its author describes it as an experimental proposal with no validated winding identity.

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

`onesheet_check.py` repeats the sheet-jump check. Its first lines give the steps.

`window` prints the correlation with the published map. For `window mid` it should be 1.00.

## Files

- `results/ink-map-v3-scan1.png`: the map, 0–255, 20 pixels per mesh node. Pixel (row, column) is mesh position (row / 20, column / 20).
- `results/mid-*.png`, `results/rho-*.png`: the test areas
- `results/onesheet-pieces.npy`: piece number of every mesh node, 0 where cut away
- `mesh/`: the Scroll Layers candidate, unchanged, with its credits
- `figures/make.py`: rebuilds the first two figures

## Licences and credits

- Code (`inkmap.py`, `onesheet_check.py`, `figures/make.py`): [MIT](LICENSE).
- Mesh, maps and figures: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), because they derive from Vesuvius Challenge data under that licence. We resampled the CT along the mesh, ran the ink models, blended tiles and adjusted contrast.
- Ink models: [Reader V3](https://huggingface.co/domenicor046/reader-v3) (MIT) and [Reader V5](https://github.com/DomRusso2/reader-v5) by Domenico Russo. Neither is included here. Reader V5 weights are CC BY-NC 4.0.
- Surface and Reader V3 wrapper: [Scroll Layers](https://github.com/andreaenea0/scroll-layers) by andreaenea0.
- Sheet-jump check: [OneSheet](https://github.com/praysimanjuntak/onesheet) by praysimanjuntak (MIT).
- Scans: Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. [Vesuvius Challenge](https://scrollprize.org/data#licenses).

Claude, an AI model by Anthropic, wrote the code, ran the analysis and drafted this page.
