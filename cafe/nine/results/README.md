# The results folder

Start with [summary.csv](summary.csv). Filter to **new** for the 100-scene comparison. Rows for bottle and coffee each contain 50 of those scenes. The old12 and old6 rows together form the 18-scene anchor set. Do not add overlapping subsets.

| File | One row represents |
|---|---|
| [fixtures.csv](fixtures.csv) | One initial scene. Position, radius, height, neck size and length use millimeters. Cup grams exclude 112 g of beads. Period is in seconds. |
| [trials.csv](trials.csv) | One controller attempt. Join on scene or index. Initial, image and actions are SHA-256 digests. Events stores the first tick of each event. |
| [summary.csv](summary.csv) | Counts per controller and split, Wilson intervals, and median simulated completion seconds among verified successes |
| [paired.csv](paired.csv) | Changes against the named comparator on matching scenes, percentage-point difference and exploratory two-sided exact paired test |
| [phase8.csv](phase8.csv) | Original GPU outcome and local repeat for one of the 18 historical scenes |
| [episodes.csv](episodes.csv) | Public episode reference, object, split, length and use or exclusion |
| [teachers.csv](teachers.csv) | One successful Phase 8 record used as an additional example. Astra is 1 if the recorded system was assigned live supervision. |
| [timing.csv](timing.csv) | One held-out fixed-tray recording, with absolute opening timing errors in milliseconds |

## How to interpret a trial

The arm name describes the **local program** that ran. The three student labels identify the source of extra demonstrations. All five ran with the same fixed grip force and camera feedback.

- **grasp** means both fingers touched. **lift** requires a subsequent rise above 25 mm with contact. **hold** marks a completed two-second test.
- **arrived**, **release**, and **clear** are controller events for entering the landing zone, initiating release and confirming withdrawal. **recontact** flags any subsequent finger contact.
- **placed** indicates the object settled at the destination. **clean12** and **clean20** include spill, drop and tip exclusions. Deadline units are simulated seconds. A clean landing can occur even when the hand loses its grip during lowering.
- **strict** is the main outcome. It requires a clean landing with verified clearance and no later finger contact.
- **steps** counts 50 ms control intervals. **max_tilt** is degrees. **spill** counts beads that escaped at any time. **spill_runs** counts attempts losing one or more beads. **interventions** counts calls changing a decision, so multiple calls may happen in a tick. **changed_paths** counts trials whose action hash differs from local control.
- **low95** and **high95** describe uncertainty in a single observed proportion. **exact_p** uses only the gained and lost pairs, with no adjustment for secondary comparisons.

[Training parameters](weights.json) · [Input hashes](freeze.json) · [Audit summary](audit.json) · [Replay](replay.mp4)
