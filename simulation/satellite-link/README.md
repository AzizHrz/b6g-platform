# Satellite link

Models a vehicle crossing urban, tunnel, suburban and rural areas, with low Earth orbit satellites at 550 km as backup.

**Status: simulated.** Orbits are computed. Bandwidth, loss and handover interruptions are assumptions. Latency was not measured from a device.

| Constellation | Availability over 600 s | Outage |
| --- | --- | --- |
| Two satellites | 100 % | 0 s |
| One satellite | 77.5 % | 135 s |

With two satellites there are two handovers, at 200 s and 425 s, with assumed interruptions of 50 and 30 ms. The larger effect is the change of link: throughput falls from 40.0 to 15.6 Mbit/s at the first handover.

![Link profile over ten minutes](figures/profile.png)

## Sources

`results/continuity.csv`, `results/continuity_1sat.csv`, `results/profile_full.csv`, `results/orbits.csv`

The code of this study will be added in version 1.1.
