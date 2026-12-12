# Worked Example: Ecology <-> Distributed Consensus Bridge

## Input Corpus (Excerpt)

1. `eco-01` (*Ecological Resilience*): Shallow lake eutrophication preceded by **critical slowing down** and rising **lag-1 autocorrelation** under an `AR(1) rolling window estimator`.
2. `cons-01` (*Distributed Consensus*): Partially synchronous view-change livelock preceded by rising commit-latency **lag-1 autocorrelation** and **critical slowing down** under an `AR(1) rolling window estimator`.
3. Generic hub noise: both papers mention **optimization** and **accuracy**.

## Expected Output

- **Verified Bridge**: `tipping point` (`Ecological Resilience`) --[`critical slowing down`]--> `consensus livelock` (`Distributed Consensus`)
  - Shared motif: `ar(1) rolling window estimator; nonlinear dynamical regime`
  - Adamic-Adar & IDF specificity: high (rare cross-domain structural term)
- **Coincidence Rejected**: `tipping point` --[`optimization`]--> `consensus livelock`
  - Status: `COINCIDENCE_REJECTED` (generic hub dominance)
