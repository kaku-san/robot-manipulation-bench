"""Aggregate the published trial tables without launching a model or simulator."""
from collections import defaultdict
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PHASES = "grip hold force land carry adapt seven eight nine".split()
COUNTS = [78, 78, 78, 120, 120, 300, 372, 234, 590]
ORIGINAL = {f"{kind}{i}" for kind in "BC" for i in range(3)}
FAMILIES = {"P": "π0.5-LIBERO", "N": "Versal-9B", "X": "Versal-16B"}
LOCAL = {"local": "Frozen controller", "skills": "Public skills",
         "student_pi": "Public + π0.5 examples", "student_9b": "Public + Versal-9B examples",
         "student_16b": "Public + Versal-16B examples"}
MODES = {"0": "original timing", "1": "timing fix", "2": "local",
         "3": "local + Astra", "6": "Astra minimal", "7": "local + script"}


def description(phase, code):
    if phase == 9:
        return LOCAL[code]
    if code in ("A", "L"):
        return "Astra + local" if code == "A" else "Local only"
    fit = {"T": " tuned", "B": " base"}[code[1]] if phase == 8 else ""
    return FAMILIES[code[0]] + fit + " / " + MODES[code[-1]]


def parse(phase, row):
    if phase <= 3:
        code, grip = row["controller"], "phase default"
    elif phase <= 5:
        code, grip = row["controller"], row["arm"]
    elif phase <= 7:
        code, grip = row["setup"], row["grip"]
    elif phase == 8:
        code, grip = row["condition"], "fixed"
    else:
        code, grip = row["arm"], "local policy"
    scene = row["scene"]
    if phase == 9:
        cohort = {"anchor": "repeat18", "new": "new100"}[row["split"]]
    elif scene in ORIGINAL:
        cohort = "original6"
    else:
        cohort = "additional6" if int(scene[1:]) < 6 else "new6"
    if phase == 8:
        assert (cohort == "new6") == (row["subset"] == "new")
    kind = "bottle" if scene.startswith("B") else "cup"
    assert row.get("kind", kind).replace("coffee", "cup") == kind
    clean = int(row["s20_clean" if phase <= 5 else "clean20"])
    lift = int(row["s20_lifted" if phase <= 5 else "lift"])
    strict = row.get("strict", "")
    assert strict in ("", "0", "1") and int(strict or 0) <= clean <= lift <= 1
    return code, grip, cohort, kind, (lift, clean, strict, row.get("source", f"P{phase}"))


def aggregate():
    groups = defaultdict(list)
    identities, originals = {}, {}
    keys = {}
    for p, name in enumerate(PHASES, 1):
        filename = "matrix.csv" if p == 8 else "trials.csv"
        path = ROOT / name / "results" / filename
        if not path.exists():  # The field guide mirrors the published rows here.
            path = ROOT / "data" / name / filename
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == COUNTS[p - 1], path
        for row in rows:
            code, grip, cohort, kind, scores = parse(p, row)
            scene, image = row["scene"], row["initial"]
            assert image and identities.setdefault((p, scene), image) == image
            if cohort == "original6":
                assert originals.setdefault(scene, image) == image
            key = (p, code, grip, scene)
            assert key not in keys, key
            keys[key] = scores
            if p == 8 and scores[-1] == "P7":
                assert code[1] == "B" and keys[7, code[0]+code[2], grip, scene] == scores
                assert identities[7, scene] == image
            for sample in (cohort, "all"):
                for obj in ("both", kind):
                    groups[p, code, grip, sample, obj].append(scores)

    results = {}
    for key, scores in sorted(groups.items()):
        p, code, grip, sample, obj = key
        lift, clean, strict, sources = zip(*scores)
        n = len(scores)
        verified_n = sum(v != "" for v in strict)
        assert verified_n in (0, n), key
        expected = {"original6": 6, "additional6": 6, "new6": 6, "new100": 100, "repeat18": 18,
                    "all": [6, 6, 6, 6, 6, 12, 12, 18, 118][p-1]}[sample]
        assert n == expected // (1 if obj == "both" else 2), key
        results[key] = dict(phase=p, code=code, setup=description(p, code), grip=grip, cohort=sample,
                            object=obj, attempts=n, lifted=sum(lift), clean20=sum(clean),
                            strict=sum(map(int, strict)) if verified_n else "",
                            strict_eligible=verified_n, reused_from_phase7=sources.count("P7") if p == 8 else 0)
    assert sum(r["reused_from_phase7"] for r in results.values()
               if r["cohort"] == "all" and r["object"] == "both") == 72
    return results


def save(rows):
    with (HERE / "results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=next(iter(rows.values())).keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows.values())


if __name__ == "__main__":
    save(aggregate())
