# Simulation and AI studies

[Version française](README.fr.md)

Design studies and results that complement the 5G platform. **Everything in this folder is simulated or computed on synthetic data.** Nothing here was measured on the running 5G core or on a real radio network.

| Topic | Question | Main result |
| --- | --- | --- |
| [QoS control](qos-control/README.md) | Can a decision tree restore a slice objective? | Mean p95 latency during overload: 66.2 ms static, 17.5 ms with the tree |
| [Placement](placement/README.md) | Where should applications run: edge, fog or cloud? | The fast heuristic is at most 3.52 % from the optimum |
| [Quantum placement](quantum-placement/README.md) | Does QAOA help on a small placement problem? | No advantage over classical solvers at this size |
| [RAN controller](ran-controller/README.md) | What does radio resource sharing cost? | V2X latency falls from 300.9 to 20.2 ms, at the expense of eMBB |
| [Satellite link](satellite-link/README.md) | Does a satellite link keep a vehicle connected? | 100 % availability with two satellites, 135 s of outage with one |
| [Sensing](sensing/README.md) | Can a radio signal detect and classify road users? | 97.5 % accuracy, 86.1 % without the speed and amplitude shortcuts |
| [Digital twin](digital-twin/README.md) | Can a model predict the effect of a change? | 16.8 % mean error on the modified slice |
| [Load forecast](load-forecast/README.md) | Does forecasting beat reacting? | Almost no gain: 6 minutes of violation against 7 |
| [Anomaly detection](anomaly-detection/README.md) | Can attacks be detected per device? | 99.4 % accuracy on synthetic traffic, 2 false isolations |
| [Datasets](datasets/README.md) | Are the data described and split safely? | 8 validated manifests, split by time |

## Code and models

The code of these studies will be added in version 1.1. The published results come from runs made on 6 to 8 December 2026.

Trained model files are not included. Their metrics and model cards are.

The figures and model cards are in French.
