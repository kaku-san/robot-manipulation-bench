"""Rebuild the README charts from the archived MuJoCo results. Requires Pillow."""
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from summarize import aggregate, save, HERE, LOCAL, FAMILIES

W = 1440
S = 2
PAPER, INK, MUTED, RULE = "#faf9f6", "#162b25", "#455d55", "#cbd7d0"
GREEN, BLUE, TRACK = "#0c654e", "#2e6292", "#e6ece9"
SCALE = ["#e9efec", "#cfe5dc", "#99cfbd", "#5fb29b", "#24816c", "#106654", "#064336"]
FACES = {"sans": ("Arial", "LiberationSans-Regular", "DejaVuSans"),
         "bold": ("Arial Bold", "LiberationSans-Bold", "DejaVuSans-Bold"),
         "title": ("Georgia", "LiberationSerif-Regular", "DejaVuSerif"),
         "mono": ("Courier New Bold", "LiberationMono-Bold", "DejaVuSansMono-Bold")}


@lru_cache(None)
def face(size, name):
    for family in FACES[name]:
        for folder in ("/System/Library/Fonts/Supplemental", "/usr/share/fonts/truetype/liberation2",
                       "/usr/share/fonts/truetype/dejavu", "."):
            try:
                return ImageFont.truetype(str(Path(folder) / (family + ".ttf")), size * S)
            except OSError:
                pass
    raise OSError("Install Arial and Georgia, Liberation fonts or DejaVu fonts.")


class Page:
    def __init__(self, height):
        self.image = Image.new("RGB", (W*S, height*S), PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def text(self, x, y, label, size=24, font="sans", color=INK, align="l", limit=None):
        label = str(label)
        while limit and face(size, font).getlength(label) > S*limit:
            size -= 1
        self.draw.text((x*S, y*S), label, font=face(size, font), fill=color, anchor=align+"m")

    def box(self, x, y, w, h, color, radius=0):
        self.draw.rounded_rectangle((x*S, y*S, (x+w)*S-1, (y+h)*S-1), radius*S, fill=color)

    def rule(self, y):
        self.box(52, y, W-104, 1, RULE)

    def cell(self, x, y, w, h, record, metric="clean20", size=24):
        if record is None:
            self.text(x+w/2, y+h/2, "—", size, "sans", "#7a8881", "m")
            return
        value, n = record[metric], record["attempts"]
        index = max(int(value > 0), round(6*value/n))
        self.box(x, y, w, h, SCALE[index], 6)
        self.text(x+w/2, y+h/2, f"{value}/{n}", size, "bold",
                  "white" if index >= 4 else (INK if index else MUTED), "m")

    def title(self, section, heading, caption):
        self.text(52, 44, "ROBOT MANIPULATION BENCH   /   MOVING CAFÉ", 21, "mono", GREEN)
        self.text(W-52, 44, section, 21, "mono", MUTED, "r")
        self.rule(74)
        self.text(50, 126, heading, 51, "title", limit=W-100)
        self.text(52, 184, caption, 25, "sans", MUTED, limit=W-104)

    def export(self, name):
        self.image.resize((W, self.image.height//S), Image.Resampling.LANCZOS).save(HERE/name)


def overview(rows):
    pg = Page(1324)
    pg.title("PHASES  01–09", "Clean transfers by model and phase",
             "A clean transfer ends with the item upright and settled on the second table, with no tip, drop or spill.")
    pg.text(52, 260, "01–08   /   SAME SIX STARTS", 23, "mono", GREEN)
    pg.text(1388, 260, "3 bottles + 3 cups per setup     ·     —  No run", 23, "sans", MUTED, "r")
    pg.text(52, 328, "With local control", 24, "bold")
    labels = ["Grip", "Hold", "Force", "Release", "Carry", "Load", "Timing", "Tuned"]
    for j, label in enumerate(labels):
        x = 367 + j*128
        c = BLUE if j == 7 else GREEN
        pg.text(x+60, 312, f"P{j+1}", 23, "mono", c, "m")
        pg.text(x+60, 340, label, 21, "bold", c, "m")
    for i, code in enumerate(["P2", "P3", "N2", "N3", "X2", "X3", "A", "L"]):
        y = 365 + i*49 + (i//2)*10
        label = {"A": "Direct Astra", "L": "Local only"}.get(code)
        if not label:
            label = FAMILIES[code[0]] + (" + Astra" if code[-1] == "3" else "")
        pg.text(52, y+21, label, 24, "bold" if i%2 == 0 or code == "L" else "sans", limit=306)
        for p in range(1, 9):
            grip = "phase default" if p <= 3 else "fixed"
            key = code if p < 8 or len(code) == 1 else code[0]+"T"+code[1]
            record = rows.get((p, key, grip, "original6", "both"))
            assert (record is None) == ((code == "L" and p < 6) or (code == "A" and p == 8))
            pg.cell(367+(p-1)*128, y, 120, 42, record)
    pg.text(52, 815, "Each cell counts clean landings by 20 seconds. P4–P8 use fixed grip. P8 uses tuned versions of all three models.", 23, "sans", MUTED, limit=1336)
    pg.text(52, 849, "These six scenes were repeated during development. The separate Phase 8 test used six new scenes.", 23, "sans", MUTED, limit=1336)
    pg.rule(886)
    pg.text(52, 930, "09   /   LOCAL CONTROLLERS", 23, "mono", GREEN)
    pg.text(1388, 930, "100 new scenes per controller    ·    50 bottles + 50 cups", 23, "sans", MUTED, "r")
    pg.text(52, 973, "The model names below identify training examples. No live VLA or Astra ran in Phase 9.", 24, "sans", MUTED, limit=1336)
    pg.text(52, 1025, "Controller or training data", 22, "bold")
    pg.text(1214, 1025, "Verified", 22, "bold", GREEN, "m")
    pg.text(1342, 1025, "Clean", 22, "bold", BLUE, "m")
    start, scale = 466, 6.4
    for tick in (0, 25, 50, 75, 100):
        pg.text(start + scale*tick, 1025, tick, 19, "mono", MUTED, "m")
    for i, (code, name) in enumerate(LOCAL.items()):
        r = rows[9, code, "local policy", "new100", "both"]
        y = 1067 + 40*i
        pg.text(52, y, name, 24, "bold" if not i else "sans", limit=393)
        pg.box(start, y-10, scale*100, 20, TRACK, 3)
        pg.box(start, y-10, scale*r["clean20"], 20, "#92b7d9", 3)
        pg.box(start, y-10, scale*r["strict"], 20, GREEN, 3)
        pg.text(1214, y, r["strict"], 25, "bold", GREEN, "m")
        pg.text(1342, y, r["clean20"], 25, "bold", BLUE, "m")
    pg.rule(1263)
    pg.text(52, 1294, "Verified transfers are included in clean landings. The hand must also release, pull away and stay clear.", 22, "sans", MUTED, limit=1336)
    pg.export("phase-by-model.png")


def configurations(rows):
    pg = Page(2220)
    pg.title("CONFIGURATIONS   /   01–08", "What changed with each control setup?",
             "Clean landings by 20 seconds across all starts in Phases 1–7. Each fraction shows successes over attempts.")
    pg.text(52, 248, "Model", 22, "bold")
    pg.text(273, 248, "Control setup", 22, "bold")
    pg.text(566, 248, "Grip", 22, "bold")
    for p in range(1, 8):
        pg.text(678+(p-1)*102+47, 248, f"P{p}", 23, "mono", GREEN, "m")
    y = 276
    displayed = set()
    for fam, title in list(FAMILIES.items())+[("", "No VLA")]:
        controls = [(fam+s, label) for s, label in
                    [("0", "Original timing"), ("1", "Timing fix"), ("6", "Astra, minimal"),
                     ("2", "Local"), ("3", "Local + Astra"), ("7", "Local + script")]]
        if not fam:
            controls = [("A", "Direct Astra + local"), ("L", "Local only")]
        pg.rule(y-6)
        pg.text(52, y+19, title, 23, "bold", GREEN, limit=213)
        for code, label in controls:
            variants = ["control"] if code[-1] in "016" else ["fixed", "adaptive"]
            for variant in variants:
                pg.text(273, y+19, label, 22, "sans", limit=280)
                grip = {"fixed": "Std / fixed", "adaptive": "Adaptive", "control": "Control"}[variant]
                pg.text(566, y+19, grip, 19, "sans", MUTED, limit=103)
                for p in range(1, 8):
                    key = (p, code, "phase default" if p <= 3 and variant != "adaptive" else variant, "all", "both")
                    data = rows.get(key)
                    if data:
                        assert key not in displayed
                        displayed.add(key)
                    pg.cell(678+(p-1)*102, y, 94, 37, data, size=21)
                y += 42
        y += 13
    assert displayed == {k for k in rows if k[0] <= 7 and k[3:] == ("all", "both")}
    pg.text(52, 1665, "Std / fixed uses the phase default in P1–P3 and fixed grip from P4. A dash means the setup was absent.", 22, "sans", MUTED, limit=1336)
    pg.text(52, 1699, "P6 and P7 include six additional scenes. The overview keeps just the original six for comparison.", 22, "sans", MUTED, limit=1336)
    pg.rule(1739)
    pg.text(52, 1780, "08   /   SIX NEW STARTS", 23, "mono", GREEN)
    pg.text(1388, 1780, "All setups use fixed grip and local control", 22, "sans", MUTED, "r")
    for j, title in enumerate(["Base", "Base + Astra", "Tuned", "Tuned + Astra"]):
        pg.text(440+j*269, 1835, title, 23, "bold", align="m")
        for k, metric in enumerate(["Clean", "Verified"]):
            pg.text(377+j*269+k*126, 1872, metric, 20, "sans", MUTED, "m")
    for i, (family, title) in enumerate(FAMILIES.items()):
        y = 1898+i*53
        pg.text(52, y+22, title, 24, "bold")
        for j, suffix in enumerate(["B2", "B3", "T2", "T3"]):
            r = rows[8, family+suffix, "fixed", "new6", "both"]
            assert not r["reused_from_phase7"]
            for k, metric in enumerate(["clean20", "strict"]):
                pg.cell(318+j*269+k*126, y, 118, 44, r, metric)
    base = rows[8, "L", "fixed", "new6", "both"]
    pg.text(52, 2097, f'Local only on the same starts     {base["clean20"]}/6 clean     ·     {base["strict"]}/6 verified', 25, "bold", GREEN)
    pg.rule(2138)
    pg.text(52, 2178, "Each setup ran once per scene. A single different outcome changes a six-scene rate by 16.7 percentage points.", 22, "sans", MUTED, limit=1336)
    pg.export("configurations.png")


if __name__ == "__main__":
    rows = aggregate()
    overview(rows)
    configurations(rows)
    save(rows)
