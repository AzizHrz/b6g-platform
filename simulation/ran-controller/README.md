# RAN controller

Simulates a near-real-time controller that moves radio resources between slices, driven by an A1-style policy.

**Status: model.** The cell is a capacity-sharing model with one queue per slice. There is no real RAN and no E2AP.

A V2X burst lasts from 60 to 180 seconds. Objectives: 20 ms for V2X, 100 ms for eMBB.

| Load | Controller | V2X latency in burst | V2X time above objective | eMBB time above objective |
| --- | --- | --- | --- | --- |
| Low | Off | 12.0 ms | 0 s | 0 s |
| Low | On | 12.0 ms | 0 s | 0 s |
| Medium | Off | 300.9 ms | 120 s | 0 s |
| Medium | On | 20.2 ms | 4 s | 123 s |
| High | Off | 300.3 ms | 120 s | 240 s |
| High | On | 34.2 ms | 110 s | 240 s |

Protecting V2X degrades eMBB, because the cell capacity is fixed. How much to protect each slice is a policy choice.

![V2X latency with and without the controller](figures/impact_medium.png)

## Sources

`results/impact.csv`, `results/sensitivity.csv`, `results/replay.json`

The code of this study will be added in version 1.1.
