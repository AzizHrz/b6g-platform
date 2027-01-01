# Integrated sensing and communication

Uses an OFDM communication signal as a radar to detect road users, then classifies them as vehicle or pedestrian.

**Status: simulated.** Echoes are synthetic. There is no multipath and no real radar data. This is a separate study from the Sionna-based one in [`experiments/sensing`](../../experiments/sensing/README.md), and the two sets of figures must not be compared directly.

| Reference SNR | Detection rate | Range error (RMSE) | Speed error (RMSE) |
| --- | --- | --- | --- |
| -50 dB | 0.536 | 1.99 m | 0.88 m/s |
| -42 dB | 0.656 | 1.62 m | 0.78 m/s |
| -34 dB | 0.853 | 1.40 m | 0.69 m/s |

The classifier reaches 0.975 accuracy, but mostly because simulated vehicles are fast and pedestrians slow. Without speed it reaches 0.873, and with shape features alone 0.861. Those lower figures are the fairer ones.

![Range-Doppler maps at three SNR levels](figures/rd_maps.png)

## Sources

`results/perf.csv`, `results/classification.csv`, `results/tradeoff.csv`, `model/metrics.json`

The code of this study will be added in version 1.1.
