# Café experiment map

Follow the project in order, [compare the graphs for all nine phases](charts/README.md) or jump to [the conclusion](nine/README.md). Earlier directory names are kept stable so published trials and simulation imports remain reproducible.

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

The newest study uses the shared simulator and scoring logic from earlier phases. It does not need any of the historical cloud launchers. Begin with `make -C nine check` from this directory.
