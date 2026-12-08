# NeuroRoute ML & Optimization Engine

## 1. Contextual Bandits
`backend/app/ml/contextual_bandit.py` extracts a normalized 10-D context vector:
`[bias, query_length_norm, complexity_estimate, requires_retrieval, requires_tool, reasoning_difficulty, latency_urgency, budget_headroom, domain_fit, availability_ratio]`
- **LinUCB**: Disjoint ridge matrix $A_a = \lambda I + \sum x x^\top$, reward vector $b_a = \sum r x$, score $\hat{\theta}_a^\top x + \alpha \sqrt{x^\top A_a^{-1} x}$.
- **Contextual Thompson Sampling**: Maintains precision matrix $B_a$ and samples $\tilde{\theta}_a \sim \mathcal{N}(\hat{\mu}_a, v^2 B_a^{-1})$.

## 2. Non-Contextual Online Policies
- **Thompson Sampling (`thompson_sampling.py`)**: Beta-Bernoulli conjugate posterior for binary CTR; Normal-Inverse-Gamma conjugate posterior for continuous multi-objective rewards.
- **UCB1 (`ucb.py`)**: Deterministic upper confidence bound with cold-start priority.

## 3. Multi-Objective Reward (`reward_model.py`)
$$R = w_q \cdot Q - w_l \cdot \tilde{L} - w_c \cdot \tilde{C} - w_f \cdot F$$
Enforces a **quality threshold gate** ($Q \ge Q_{\min}$ and `success == True`); cheap broken responses cannot achieve positive reward.

## 4. Budget Allocation Controller (`budget_optimizer.py`)
Separated from reward learning. Converts route estimates into traffic weights subject to:
- Availability & per-route spending caps
- Minimum exploration floor (`min_exploration_pct`)
- Maximum concentration cap (`max_route_allocation_pct`)
- Gradual step-size damping (`max_step_delta_pct`)
- Exact `100.0000%` sum via `Decimal` rounding adjustment.
