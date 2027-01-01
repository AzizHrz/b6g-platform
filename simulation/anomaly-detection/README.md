# Anomaly detection

Detects UDP floods, registration storms and port scans from five-second traffic windows per device, then asks the actuator to isolate the device.

**Status: synthetic.** Traffic windows are generated, and isolation runs against an in-memory actuator.

| Model | Precision | Recall | F1 |
| --- | --- | --- | --- |
| Isolation forest, trained on normal traffic only | 0.879 | 0.539 | 0.669 |
| Random forest, macro average | | | 0.986 |

The random forest reaches 0.994 accuracy because each generated attack has a distinct signature. Treat it as an upper bound, not as expected performance on real traffic.

In a 20-minute stream with 70 attack episodes, 57 were detected, 13 came from devices already isolated and none was missed. Two legitimate devices were isolated by mistake. Median processing time was 61.8 ms.

![Confusion matrix on synthetic traffic](figures/confusion.png)

## Sources

`results/metrics.csv`, `results/stream_summary.json`, `results/by_intensity.csv`, `model/`

The code of this study will be added in version 1.1.
