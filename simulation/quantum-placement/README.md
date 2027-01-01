# Quantum placement

Rewrites a reduced placement problem as a QUBO and solves it with QAOA on an ideal, noise-free simulator.

**Status: simulated.** No quantum hardware was used.

| Method | Mean probability of the optimal state | Median time |
| --- | --- | --- |
| Enumeration | 1 | 0.07 ms |
| PuLP / CBC | 1 | 8.14 ms |
| QAOA, depth 1 | 0.0159 | 1.54 s |
| QAOA, depth 2 | 0.0169 | 2.42 s |
| QAOA, depth 3 | 0.0301 | 3.07 s |
| Uniform draw | 0.0020 | |

QAOA does better than a uniform draw but is far less reliable and far slower than the classical solvers. **No quantum advantage is shown.** The problem has 9 qubits and 10 seeds were run per depth.

![Probability of the optimal state by depth](figures/prob_vs_p.png)

## Sources

`results/compare.csv`, `results/runs.csv`, `results/equivalence.json`

The code of this study will be added in version 1.1.
