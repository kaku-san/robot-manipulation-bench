# Café experiment map

Follow the project in order, [compare all ten phases](ten/results/phase-by-model.png) or jump to [the conclusion](ten/README.md). Earlier directory names are kept stable so published trials and simulation imports remain reproducible.

| Study | Source | Question |
|---|---|---|
| First simulation | [cafe.py](cafe.py) · [lessons.py](lessons.py) · [skill.py](skill.py) | Can a stationary bottle or cup be moved at all? |
| Motion tracking | [moving](moving/) · [tracking](tracking/) | Can a hand intercept an object that keeps moving? |
| 1–2 | [grip](grip/) · [hold](hold/) | Is the grip real and can it survive a pause? |
| 3–4 | [force](force/) · [land](land/) | How does force affect delivery and release? |
| 5–6 | [carry](carry/) · [adapt](adapt/) | Can the robot place objects cleanly across different loads? |
| 7 | [seven](seven/) | Does a live supervisor beat a preset instruction? |
| 8 | [eight](eight/) | Do adapted VLA movement heads improve verified transfers? |
| 9 | [nine](nine/) | Can compact learned skills beat the frozen local controller? |
| 9 on GPU | [LitchiCore](litchi/results/README.md) | What changes under different contact physics? |
| 10 | [Rim-relative grip](ten/README.md) | Does the grip change work on fresh positions? |

Open [all videos](ten/VIDEOS.md), [the matched results](ten/results/paired.csv) or [the reproduction guide](ten/METHODS.md).
