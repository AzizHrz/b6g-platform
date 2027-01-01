# Digital twin

Predicts slice latency before a change is applied, and refuses changes that would break an objective.

**Status: synthetic.** The twin is compared with another model, not with the 5G platform. The errors below say nothing about accuracy on a real network. This is a separate study from the Sionna-calibrated twin in [`experiments/digital-twin`](../../experiments/digital-twin/README.md).

| Check | Mean p95 error |
| --- | --- |
| Steady state (day, night, satellite) | 2.8 % |
| Ten bandwidth changes, modified slice | 16.8 % |
| Ten bandwidth changes, all slices | 8.5 % |

The 15 % target is met in steady state and missed on modified slices. The worst case is 61.7 %, on a saturated slice whose true load the twin cannot see.

Of five proposed changes, the twin refused the four that would break an objective and approved one.

![Predicted and observed latency for ten changes](figures/whatif_pred_obs.png)

## Sources

`results/steady.csv`, `results/whatif.csv`, `results/guard.csv`

The code of this study will be added in version 1.1.
