# QoS control

A decision tree chooses whether to hold, raise or lower the guaranteed bandwidth of a slice.

**Status: synthetic.** The network response is an analytical queue model, not the 5G platform.

## Scenario

V2X load rises from 3 to 24 Mbit/s for 150 seconds, above the 20 Mbit/s guarantee. Results are averages over 5 noise seeds.

| Mode | Mean p95 latency during overload | Time outside the 20 ms objective | Final V2X bandwidth |
| --- | --- | --- | --- |
| Static | 66.16 ms | 150 s | 20 Mbit/s |
| Threshold rule | 21.76 ms | 15 s | 45 Mbit/s |
| Decision tree | 17.53 ms | 15 s | 28.5 Mbit/s |

The tree does not recover faster than the threshold rule. It keeps a larger margin and releases bandwidth afterwards.

On its test set the tree reaches 0.891 accuracy, against 0.395 for always holding.

![V2X latency and bandwidth in the three modes](figures/compare_p95.png)

## Sources

`results/compare.csv`, `results/tree_metrics.csv`, `model/metrics.json`

The code of this study will be added in version 1.1.
