"""Draw the measured grip-site heights through the first close request."""
import json
from PIL import Image, ImageDraw
from .replay import font
from .approach import OUT


def main():
    folder = OUT / "approach"
    rows = json.loads((folder / "audit.json").read_text())["trials"]
    dark, muted, paper = "#142F29", "#48645E", "#F8F7F1"
    series = [("inkling", "Inkling", "#00775B"), ("old", "Earlier Versal", "#9D5911"),
              ("solo", "Latest Versal", "#66429E")]
    canvas = Image.new("RGB", (3200, 1660), paper)
    d = ImageDraw.Draw(canvas)
    def xy(x, y):
        return round(x * 2), round(y * 2)
    def label(x, y, s, size=20, color=dark, bold=False, anchor="lm"):
        d.text(xy(x, y), s, fill=color, font=font(size*2, bold), anchor=anchor)
    def line(x, y, a, b, color, weight=1):
        d.line([xy(x, y), xy(a, b)], fill=color, width=weight*2)
    def dot(x, y, color, r=7):
        d.ellipse([xy(x-r,y-r),xy(x+r,y+r)], fill=color)
    label(67, 56, "LIBERO SPATIAL     /     BLACK BOWL     /     THREE MATCHED STARTS", 19, series[0][2], True)
    label(65, 119, "Where was the hand when it started to close?", 49, bold=True)
    label(67, 179, "Height above the bowl center in centimeters. Each line ends at the first close command.", 26, muted)
    for (key, title, color), x in zip(series, (71, 295, 591)):
        line(x, 241, x+48, 241, color, 5)
        dot(x+48, 241, color)
        label(x+68, 241, title, 24, color, True)
    label(1525, 241, "Dotted line = step 40", 22, muted, anchor="rm")
    for i, r in enumerate(rows):
        left = 109 + i * 500
        def X(t):
            return left + t*3.55
        def Y(h):
            return 656 - h*8.45
        label(left, 288, "Trial " + str(i), 25, dark, True)
        for h in (0, 10, 20, 30, 40):
            line(left, Y(h), X(120), Y(h), "#D0DBD3" if h else "#79978C", 1)
            label(left-13, Y(h), str(h), 19, muted, anchor="rm")
        for y in range(320, 655, 10):
            line(X(40), y, X(40), y+4, "#728D87", 2)
        for step in (0, 40, 80, 120):
            label(X(step), 684, str(step), 19, muted, anchor="mm")
        for key, title, color in series:
            trace = r[key]["height_cm_through_close"]
            end = r[key]["first_close"]
            assert len(trace) == end+1
            d.line([xy(X(t), Y(h)) for t,h in enumerate(trace)], fill=color, width=9, joint="curve")
            dot(X(end), Y(trace[-1]), color)
            dx, dy = {"inkling": (-31, 0), "old": (0, -22), "solo": (12, -23)}[key]
            label(X(end)+dx, Y(trace[-1])+dy, str(end), 20, color, True, anchor="mm")
        label(X(60), 720, "Simulator step", 19, muted, anchor="mm")
    line(66, 755, 1533, 755, "#C6D2CB")
    label(66, 792, "Each step lasts 0.05 simulated seconds. The dots mark commands. Actual finger contact can occur later.", 22, muted)
    canvas.resize((1600,830), Image.Resampling.LANCZOS).save(folder/"height.png")


if __name__ == "__main__":
    main()
