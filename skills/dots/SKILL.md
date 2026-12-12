---
name: dots
description: Neurosymbolic cross-domain literature-based discovery (`connect-the-dots`). Extracts typed Concept/Method/Dataset/Finding nodes, preserves CANDIDATE_ALIAS pairs without silent merging, discovers Swanson-style ABC bridges with Adamic-Adar & IDF hub penalties, audits bridges via Coincidence Filter, and exports Research Passports and dark-mode Ego-Hypergraph HTML Dossiers.
---

# Connect the Dots (`/dots`)

Find connections that keyword search misses.

## When to use

- Discovering non-obvious structural bridges between disjoint scientific domains (for example Ecology, Queueing Networks, Distributed Consensus).
- Filtering out seductive generic-hub coincidences (`optimization`, `accuracy`, `machine learning`).
- Exporting an auditable **Research Passport** (JSON-LD 1.1, Markdown, or dark-mode Ego-Hypergraph HTML Dossier).

## Workflow

1. **Ingest**: Extract `Concept`, `Method`, `Dataset`, and `Finding` nodes; flag `CANDIDATE_ALIAS` pairs without silent merging; build role-typed `(Method, Dataset, Condition, Outcome)` hyperedges.
2. **Bridge**: Discover Swanson-style `A -> B -> C` cross-domain bridges and shared relational motifs, applying Adamic-Adar and IDF hub penalties.
3. **Validate & Explain**: Audit scope compatibility, disjoint publication provenance, and supporting/negative passages. Label unverified bridges `HYPOTHESIS_CANDIDATE`.
4. **Export**: Emit signed Research Passports or dark-mode Ego-Hypergraph HTML Dossiers.

## Commands

- Terminal: `dots demo`, `dots bridge --input corpus.json`, `dots export --format html --output dossier.html`
- Slash command: `/dots`
- MCP server: `dots mcp`
