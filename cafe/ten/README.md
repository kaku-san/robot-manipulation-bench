# Phase 10 in progress · 86 of 100 main scenes compared

Last snapshot 14:17 UTC. This is an interim score on complete pairs only. All five controllers must finish each bottle and cup before either enters the table. The 18 repeat scenes stay separate.

[Watch the comparison](https://huggingface.co/kakusanjain/robot-manipulation-bench/blob/main/ten/comparison.mp4) · [Uploaded recordings](https://huggingface.co/kakusanjain/robot-manipulation-bench/tree/main/ten/videos) · [Simulator code](https://github.com/kaku-san/robot-manipulation-bench/tree/main/cafe/ten)

The revised grip aims 23 mm below the estimated cup rim. The bottle rule stays the same. The scores count clean landings with a verified release and no later touch. The model names identify examples used to fit small controllers. No live VLA or Astra ran in these phases.

| Controller | Phase 9 on LitchiCore | Phase 10 on LitchiCore |
|---|---:|---:|
| Local | 47/86 | 63/86 |
| Public skills | 42/86 | 66/86 |
| Public + π0.5 examples | 42/86 | 63/86 |
| Public + 9B examples | 43/86 | 60/86 |
| Public + 16B examples | 43/86 | 64/86 |

**Fresh cup check** · On 20 completed pairs, the original local controller verified 5 transfers and the revised controller verified 18. These separate checks use previously unseen cup positions.

The main benchmark uses beads. The separate liquid replays have their own controls. Only complete and validated recordings will enter the closing analysis.
