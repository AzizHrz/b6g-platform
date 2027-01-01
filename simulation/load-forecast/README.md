# Load forecast

Forecasts slice throughput five minutes ahead and scales an edge service before the load arrives.

**Status: synthetic.** The traffic is generated, and the effect of replicas is a model with an assumed two-minute start delay.

| Slice | Forecast error (MAE) | Error when assuming no change | Gain |
| --- | --- | --- | --- |
| eMBB | 1.567 Mbit/s | 1.651 Mbit/s | 5.1 % |
| V2X | 0.290 Mbit/s | 0.294 Mbit/s | 1.2 % |
| mIoT | 0.046 Mbit/s | 0.229 Mbit/s | 79.9 % |

| Scaling over three days | Minutes in violation | Average replicas |
| --- | --- | --- |
| Forecast-based | 6 | 2.16 |
| Reactive | 7 | 2.11 |
| Fixed at 3 | 197 | 3.00 |

Dynamic scaling is much better than a fixed size. Forecasting adds almost nothing over reacting, and a one-minute difference from a single data seed is not conclusive. The mIoT gain comes from the exact periodicity of the generated traffic.

![Forecast-based and reactive scaling](figures/scaling.png)

## Sources

`results/metrics.csv`, `results/proactive_summary.csv`, `results/sensitivity.csv`, `model/metrics.json`

The code of this study will be added in version 1.1.
