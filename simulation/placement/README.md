# Edge, fog and cloud placement

Chooses where six applications run, under CPU, memory and latency limits. The [formulation](formulation.md) gives the full model.

**Status: model.** Tier capacities come from `config/scenario.yaml`. Application demands, weights and costs are assumptions.

| Load | Optimal cost | Heuristic cost | Gap |
| --- | --- | --- | --- |
| Low (0.6) | 66.60 | 66.60 | 0 % |
| Nominal (1.0) | 181.60 | 188.00 | 3.52 % |
| High (1.4) | 343.84 | 343.84 | 0 % |

The optimum takes 9.3 to 11.4 ms to compute, the heuristic about 0.02 ms. A classifier trained on optimal solutions agrees with the optimum on 98.4 % of 310 checked deployments, with a median decision time of 7.92 ms.

Six applications say nothing about larger problems.

![Cost of the optimum and of the heuristic](figures/scenarios.png)

## Sources

`results/scenarios.csv`, `results/decision_timing.csv`, `results/applied.csv`, `model/metrics.json`

The code of this study will be added in version 1.1.
