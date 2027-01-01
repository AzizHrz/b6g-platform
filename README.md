# B6G: a 5G slice operations platform

[Version française](README.fr.md)

B6G runs a real 5G standalone core with three network slices, measures each slice, and adjusts its bandwidth automatically when a service objective is broken. The reference scenario is a connected road corridor where vehicle messages (V2X) must stay under 20 ms, even under overload.

The Open5GS core also runs on Kubernetes: a four-node k3d cluster, deployed with Helm, currently with one slice. See [5G core on Kubernetes](#5g-core-on-kubernetes).

![Static versus dynamic slicing on the V2X slice](experiments/dynamic-slicing/figures/statique_vs_dynamique_v2x.png)

## Results

Overload of the V2X slice: 60 Mbit/s offered against a 40 Mbit/s cap, for 90 seconds.

| Indicator | Static slicing | Automatic control |
| --- | --- | --- |
| Median p95 latency, V2X | 137 ms | 0.38 ms |
| Samples within the 20 ms objective | 5.9 % | 70.6 % |
| Average V2X throughput | 39.0 Mbit/s | 54.8 Mbit/s |
| Probe loss | 38.2 % | 12.1 % |

The radio link is emulated by UERANSIM and adds no radio delay, so these latencies compare the two modes; they do not predict a live network. Method and raw data: [dynamic slicing](experiments/dynamic-slicing/README.md).

## Architecture

```mermaid
flowchart LR
  UE[30 emulated UEs] --> GNB[gNB, UERANSIM]
  GNB -->|N2| CP[Open5GS control plane]
  GNB -->|N3, GTP-U| UPF[One UPF per slice: eMBB, V2X, mIoT]
  CP -->|N4, PFCP| UPF
  UPF -->|N6| DN[Data network]
  UPF --> PROM[Prometheus and Grafana]
  CP --> PROM
  PROM --> AUTO[Slice autoscaler]
  AUTO -->|REST| ACT[Actuator API]
  ACT -->|bandwidth| UPF
```

## 5G core on Kubernetes

- One k3s server and three agents, labelled edge, fog and cloud.
- Open5GS and the UERANSIM gNB installed from pinned Helm charts, with values generated from the same scenario file as the Docker Compose version.
- Horizontal pod autoscaling from 1 to 10 replicas, measured under load on a test application, not on the 5G functions.
- Five real deployment failures, each with its cause and fix, in the [Kubernetes notes](experiments/kubernetes-core/README.md).

```bash
make up-k8s k8s-namespaces k8s-connect k8s-obs
make k8s-core
```

The control loop and the three-slice results above still run on Docker Compose. Moving them to Kubernetes is the next step.

## What it shows

- **5G core operations:** Open5GS with one SMF and one UPF per slice, and 30 registered UEs.
- **Closed-loop automation:** a Python control loop that acts only through a validated API.
- **Observability:** Prometheus recording rules and Grafana dashboards per slice.
- **Software practice:** versioned JSON schemas and OpenAPI contracts, mocks, automated tests and CI.

## Quick start

Requirements: Linux x86-64, Docker with Compose, Python 3.11 or later, the SCTP kernel module and 16 GB of memory. The reference machine has 32 GB. See the [setup guide](docs/setup/ENVIRONMENT.md).

Run the checks without the 5G platform:

```bash
make setup
make test
```

Start the platform, then the control loop:

```bash
make check
make up-core up-obs up-actuator up-probes
make core-status
make up-autoscaler
```

Grafana is then at http://127.0.0.1:3000.

## Repository guide

| Path | Content |
| --- | --- |
| `config/scenario.yaml` | Single source for slices, UEs, links and objectives |
| `platform/core`, `platform/k8s` | 5G core on Docker Compose and on Kubernetes |
| `platform/actuator`, `platform/loop` | Actuator API and control loops |
| `platform/observability` | Prometheus and Grafana |
| `contracts`, `tests` | API contracts and automated tests |
| `experiments` | Measured experiments, with method, results and limits |
| `simulation` | Results of the simulation and AI studies (simulated or synthetic data) |

The detailed documentation is in French for now. English versions are being added.

## Versions

**Version 1.0**, the first complete version, covers the three-slice 5G core, per-slice monitoring, automatic bandwidth control, a first Kubernetes deployment, and the simulation and AI studies. See the [releases](https://github.com/AzizHrz/b6g-platform/releases).

**Version 2**, in progress, goes further: full multi-slice operation on Kubernetes, GitOps delivery, alerting and incident response, security hardening, and automated installation.

## Limits

- The radio access network is emulated: no radio channel, interference or handover.
- Everything runs on one machine, so there is no physical network between nodes.
- This is a test platform, not a production deployment.

## Contributors

Aziz Harzallah, Mohamed Aziz Omri, Wiem Harbaoui and Nermine Latrous.
