<p align="center">
  <img src="assets/logo.png" width="220" alt="Connect the Dots mascot logo" />
</p>

<h1 align="center">Connect the Dots</h1>

<p align="center"><em>Find connections that keyword search misses.</em></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License" /></a>
  <a href="https://github.com/himanshu5trpth/connect-the-dots/releases"><img src="https://img.shields.io/badge/Release-v1.0.0-teal.svg" alt="Release v1.0.0" /></a>
  <a href="#platform-packages"><img src="https://img.shields.io/badge/Platforms-Claude%20%7C%20Antigravity%20%7C%20Codex-blueviolet.svg" alt="Platforms" /></a>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/himanshu5trpth/connect-the-dots/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

Connect the Dots (`dots`) is a zero-dependency neurosymbolic literature-based discovery tool and agent skill. It extracts typed `Concept`, `Method`, `Dataset`, and `Finding` nodes from cross-domain papers, builds role-typed `(Method, Dataset, Condition, Outcome)` hyperedges, and uncovers Swanson-style `A -> B -> C` bridges between disjoint research fields while demoting generic hub words like `optimization` or `accuracy`.

## Why it matters and who benefits

Keyword search fails when two fields study the same underlying mechanism under different vocabulary. An ecologist tracking lake eutrophication and a distributed-systems engineer tracking view-change livelock rarely cite each other. Connect the Dots surfaces structural mathematical bridges across disjoint clusters and filters out false-positive hub coincidences before you spend weeks chasing a mirage.

- **Researchers and PhD students**: discover cross-domain hypotheses backed by disjoint provenance and concrete validation checks.
- **R&D teams and engineers**: spot shared failure modes across systems, queueing networks, and telemetry without manual literature sweeps.
- **AI agents (Claude, Antigravity, Codex)**: run deterministic, read-only discovery pipelines via CLI or stdio MCP 2026 JSON-RPC 2.0.

## How it works

<p align="center">
  <img src="assets/overview.png" alt="Connect the Dots quick overview" />
</p>

## See it run

<p align="center">
  <img src="assets/demo.gif" alt="Connect the Dots terminal and HTML dossier walkthrough" />
</p>

Full terminal output from the demo run is recorded in [`assets/demo-transcript.txt`](assets/demo-transcript.txt).

## Platform packages

| Platform | Entry Point | Discovery / Transport |
| :--- | :--- | :--- |
| **Claude** | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` | `skills/dots/SKILL.md`, `/dots` |
| **Antigravity** | `plugin.json`, `.agents/plugins/marketplace.json` | `skills/dots/SKILL.md`, `skills/connect-the-dots/SKILL.md` |
| **ChatGPT / Codex** | `plugin.json`, `skills/dots/SKILL.md` | `dots mcp` (stdio MCP 2026 JSON-RPC 2.0) |
| **CLI / Direct ZIP** | `dots` (POSIX), `dots.cmd` (Windows), `pyproject.toml` | `dots --help` |

## Install

### Claude

```bash
claude plugin marketplace add himanshu5trpth/connect-the-dots
claude plugin install connect-the-dots
```

### Antigravity

Clone the repository and point Antigravity to `.agents/plugins/marketplace.json` or `skills/dots/SKILL.md`:

```bash
git clone https://github.com/himanshu5trpth/connect-the-dots.git
```

### ChatGPT / Codex

Clone the repository and register `dots mcp` (or `skills/dots/SKILL.md`) in your Codex configuration:

```bash
git clone https://github.com/himanshu5trpth/connect-the-dots.git
cd connect-the-dots
PYTHONPATH=src python -m connect_the_dots.cli mcp
```

### Local pip or Direct ZIP

```bash
pip install git+https://github.com/himanshu5trpth/connect-the-dots.git
```

Or download the [latest ZIP archive](https://github.com/himanshu5trpth/connect-the-dots/archive/refs/heads/main.zip), extract it, and run `./dots --help` (Linux/macOS) or `dots.cmd --help` (Windows).

## Quick start

```bash
dots doctor
dots --verbose demo
dots --format html --output dossier.html demo
```

## Detailed workflow

<p align="center">
  <img src="assets/architecture.png" alt="Connect the Dots full component architecture" />
</p>

1. **Ingest and Alias Guard (`ingest`)**: parses JSON or JSONL paper records into `Concept`, `Method`, `Dataset`, and `Finding` nodes. Surface-similar terms are flagged as `CANDIDATE_ALIAS` and never silently merged. Each paper produces a role-typed `(Method, Dataset, Condition, Outcome)` hyperedge.
2. **Bridge Finder (`bridge`)**: searches for Swanson-style `A -> B -> C` paths across disjoint domain clusters where `A` and `C` never co-occur directly. Applies Adamic-Adar (`1 / log(1 + deg(B))`) and IDF (`log((N + 1) / (df(B) + 0.5))`) penalties so generic hubs sink while structural bridges rise.
3. **Coincidence Filter and Evidence Web (`validate`, `explain`)**: audits each candidate for disjoint publication/author provenance, dynamical scope compatibility, and negative notes. Unverified bridges are labeled `HYPOTHESIS_CANDIDATE`.
4. **Research Passport and Ego-Hypergraph Dossier (`export`)**: writes deterministic JSON, canonical JSON-LD 1.1, Markdown, or a dark-mode interactive HTML Ego-Hypergraph Bridge Dossier.

## Commands and options

Global flags:

- `--help`, `--version`
- `--config <path>`
- `--output <path>`, `-o <path>`
- `--format {text,json,jsonld,markdown,html}`, `-f`
- `--verbose`, `-v`
- `--quiet`, `-q`
- `--dry-run`
- `--no-color`

Subcommands:

- `doctor`: verify Python 3.11+ stdlib readiness and read-only policy.
- `demo`: run the curated Ecology, Queueing Networks, and Distributed Consensus fixture.
- `inspect`: inspect corpus domains, entities, and `CANDIDATE_ALIAS` pairs.
- `ingest`: extract typed nodes, aliases, and role hyperedges.
- `bridge`: run Swanson ABC discovery with Adamic-Adar and IDF hub penalties.
- `explain`: inspect provenance, supporting passages, and proposed checks for a bridge.
- `validate`: run the Coincidence Filter across all candidate bridges.
- `verify`: verify deterministic SHA-256 `ResearchPassport` reproducibility.
- `export`: export the signed Research Passport in any supported format.
- `mcp`: start the stdio MCP 2026 JSON-RPC 2.0 server.
- `install-host {claude,antigravity,codex}`: print host setup instructions.

## Testing

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## License

MIT License. Copyright (c) 2026 Himanshu Tripathi. See [`LICENSE`](LICENSE).
