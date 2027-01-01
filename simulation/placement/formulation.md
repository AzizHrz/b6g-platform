# T11.1 - Formulation du placement Edge / Fog / Cloud

**Realisme : MODELE.** Niveaux (capacite, RTT ajoute) : `config/scenario.yaml` § `tiers`. Catalogue des applications, poids et couts :
hypotheses de l'etude (voir `intelligence/optim/placement.py`), non mesurees.

## Ensembles et donnees
- Applications a ∈ A (6) ; niveaux t ∈ T = {edge, fog, cloud}.
- Demandes : c_a (millicoeurs), m_a (Mo). Capacites utilisables : C_t = 0,8 × cpu_t × (1 − fond_t) et M_t = 0,8 × mem_t × (1 − fond_t),
  ou fond_t est la part de charge hors applications gerees (0,8 = marge de 20 %).
- r_t : RTT ajoute par le niveau t (edge 2 ms, fog 10 ms, cloud 40 ms) ; R_a : RTT maximal tolere par l'application a.
- w_a : poids de latence de a (utilisateurs / criticite) ; p_t : prix relatif d'un coeur (edge 3, fog 2, cloud 1) ; mu = 4.

## Variables
x_{a,t} ∈ {0,1} : 1 si l'application a est placee sur le niveau t. Les variables n'existent que pour les niveaux admissibles (r_t ≤ R_a).

## Contraintes
1. Une seule position par application : Σ_t x_{a,t} = 1, pour tout a.
2. CPU : Σ_a c_a x_{a,t} ≤ C_t, pour tout t.
3. Memoire : Σ_a m_a x_{a,t} ≤ M_t, pour tout t.
4. Latence tolerée (contrainte dure) : x_{a,t} = 0 si r_t > R_a.

## Objectif (a minimiser)
Σ_a Σ_t [ w_a · r_t + mu · p_t · c_a / 1000 ] · x_{a,t}   (latence ponderee + cout de ressources)

Latence prevue reportee : L = Σ_a w_a r_{t(a)} / Σ_a w_a (RTT ajoute moyen pondere, en ms). Ce n'est pas une latence de bout en bout
mesuree : c'est le seul terme que le modele fait varier avec le placement.

## Resolution
- Optimum : PuLP + CBC (`solve_pulp`), validé contre l'enumeration exhaustive 3^6 = 729 affectations (`solve_bruteforce`).
- Heuristique (`solve_greedy`) : applications triees par RTT tolere croissant, chacune sur le niveau admissible de cout minimal ayant
  encore de la place.
- Decision IA : arbre de decision entraine sur les optima (voir `train_placement.py`), politique `placement` de l'API Decision.
