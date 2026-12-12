"""Report formatters: Terminal, JSON, JSON-LD, Markdown, and Dark-Mode Ego-Hypergraph HTML Dossier."""

from __future__ import annotations

import html
import json
from typing import Any

from .models import BridgeStatus, ResearchPassport
from .storage import to_jsonld


def _c(text: str, code: str, no_color: bool) -> str:
    if no_color:
        return text
    return f"\033[{code}m{text}\033[0m"


def format_terminal(passport: ResearchPassport, no_color: bool = False, verbose: bool = False) -> str:
    """Render a detective-styled terminal summary of the ResearchPassport."""
    lines: list[str] = []
    title = _c("CONNECT THE DOTS :: Corkboard Case File", "1;36", no_color)
    lines.append(title)
    lines.append(
        f"Run {passport.run_id} | Papers: {passport.corpus_size} | "
        f"Nodes: {len(passport.nodes)} | Hyperedges: {len(passport.hyperedges)} | "
        f"Aliases flagged: {len(passport.aliases)}"
    )
    lines.append(f"Domains: {', '.join(passport.domains)}")
    lines.append("-" * 72)

    verified = [b for b in passport.bridges if b.status == BridgeStatus.VERIFIED_BRIDGE]
    hypo = [b for b in passport.bridges if b.status == BridgeStatus.HYPOTHESIS_CANDIDATE]
    rejected = [b for b in passport.bridges if b.status == BridgeStatus.COINCIDENCE_REJECTED]

    lines.append(
        f"Bridges -> {_c(str(len(verified)) + ' VERIFIED', '1;32', no_color)} | "
        f"{_c(str(len(hypo)) + ' HYPOTHESIS', '1;33', no_color)} | "
        f"{_c(str(len(rejected)) + ' REJECTED HUBS', '1;31', no_color)}"
    )
    lines.append("")

    for br in verified[:5]:
        badge = _c("[VERIFIED]", "1;32", no_color)
        lines.append(
            f"{badge} {br.source_concept} ({br.source_domain}) "
            f"--[{_c(br.bridge_term, '1;35', no_color)}]--> "
            f"{br.target_concept} ({br.target_domain})"
        )
        lines.append(
            f"   Specificity: {br.specificity_score:.3f} (AA={br.adamic_adar_penalty:.3f}, "
            f"IDF={br.idf_specificity:.3f}) | Motif: {br.shared_motif}"
        )

    if hypo:
        lines.append("")
        for br in hypo[:3]:
            badge = _c("[HYPOTHESIS_CANDIDATE]", "1;33", no_color)
            lines.append(
                f"{badge} {br.source_concept} ({br.source_domain}) "
                f"--[{br.bridge_term}]--> {br.target_concept} ({br.target_domain}) "
                f"(spec={br.specificity_score:.3f})"
            )

    if rejected:
        lines.append("")
        lines.append(_c("Coincidence Filter (Demoted Generic Hubs):", "1;31", no_color))
        for br in rejected[:3]:
            lines.append(
                f"  x {br.source_concept} --[{br.bridge_term}]--> {br.target_concept} "
                f"(spec={br.specificity_score:.3f} | {br.rationale})"
            )

    if verbose and passport.aliases:
        lines.append("")
        lines.append(_c("Alias Audit (Never Silently Merged):", "1;34", no_color))
        for al in passport.aliases[:6]:
            lines.append(f"  ? '{al.surface_a}' <-> '{al.surface_b}' (sim={al.similarity:.2f}, {al.status.value})")

    lines.append("-" * 72)
    lines.append(f"Digest: {passport.digest[:24]}...")
    return "\n".join(lines)


def format_markdown(passport: ResearchPassport) -> str:
    """Render a clean Markdown Research Passport."""
    lines = [
        f"# Connect the Dots — Research Passport (`{passport.run_id}`)",
        "",
        f"- **Corpus Size**: {passport.corpus_size} papers",
        f"- **Domains**: {', '.join(passport.domains)}",
        f"- **Typed Nodes**: {len(passport.nodes)}",
        f"- **Role-Typed Hyperedges**: {len(passport.hyperedges)}",
        f"- **Candidate Aliases Preserved**: {len(passport.aliases)}",
        f"- **Digest**: `{passport.digest}`",
        "",
        "## Discovered Cross-Domain Bridges",
        "",
        "| Status | Source (`Domain`) | Bridge Term | Target (`Domain`) | Specificity | Shared Motif |",
        "| :--- | :--- | :--- | :--- | ---: | :--- |",
    ]
    for b in passport.bridges[:20]:
        lines.append(
            f"| `{b.status.value}` | {b.source_concept} (`{b.source_domain}`) | **{b.bridge_term}** | "
            f"{b.target_concept} (`{b.target_domain}`) | {b.specificity_score:.3f} | {b.shared_motif} |"
        )
    if passport.audits:
        lines.extend(["", "## Evidence Web & Proposed Validation Checks", ""])
        for au in passport.audits[:6]:
            if au.final_status == BridgeStatus.COINCIDENCE_REJECTED:
                continue
            lines.append(f"### Bridge `{au.bridge_id}` ({au.final_status.value})")
            lines.append(f"- **Provenance Disjoint**: {au.provenance_disjoint} | **Scope Compatible**: {au.scope_compatible}")
            for sp in au.supporting_passages:
                lines.append(f"- Evidence: {sp}")
            for chk in au.proposed_checks:
                lines.append(f"- Proposed Check: {chk}")
            lines.append("")
    return "\n".join(lines)


def format_html_dossier(passport: ResearchPassport) -> str:
    """Render a dark-mode interactive HTML Ego-Hypergraph Bridge Dossier."""
    payload_json = json.dumps(passport.to_dict(), indent=2)
    top_verified = next((b for b in passport.bridges if b.status == BridgeStatus.VERIFIED_BRIDGE), None)
    top_rejected = next((b for b in passport.bridges if b.status == BridgeStatus.COINCIDENCE_REJECTED), None)

    v_src = html.escape(top_verified.source_concept if top_verified else "Tipping Point")
    v_dom_a = html.escape(top_verified.source_domain if top_verified else "Ecological Resilience")
    v_bridge = html.escape(top_verified.bridge_term if top_verified else "Critical Slowing Down")
    v_tgt = html.escape(top_verified.target_concept if top_verified else "Consensus Livelock")
    v_dom_b = html.escape(top_verified.target_domain if top_verified else "Distributed Consensus")

    r_hub = html.escape(top_rejected.bridge_term if top_rejected else "optimization")

    rows_html = []
    for b in passport.bridges[:30]:
        st = b.status.value
        badge_cls = (
            "badge-verified"
            if b.status == BridgeStatus.VERIFIED_BRIDGE
            else ("badge-hypo" if b.status == BridgeStatus.HYPOTHESIS_CANDIDATE else "badge-rejected")
        )
        rows_html.append(
            f'<tr class="bridge-row" data-status="{html.escape(st)}" data-id="{html.escape(b.bridge_id)}">'
            f'<td><span class="badge {badge_cls}">{html.escape(st)}</span></td>'
            f'<td><strong>{html.escape(b.source_concept)}</strong><br><span class="muted">{html.escape(b.source_domain)}</span></td>'
            f'<td class="bridge-cell">{html.escape(b.bridge_term)}</td>'
            f'<td><strong>{html.escape(b.target_concept)}</strong><br><span class="muted">{html.escape(b.target_domain)}</span></td>'
            f'<td class="num">{b.specificity_score:.3f}</td>'
            f'<td class="muted">{html.escape(b.shared_motif)}</td>'
            f"</tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Connect the Dots — Ego-Hypergraph Bridge Dossier</title>
<style>
  :root {{
    --bg: #0b1020;
    --panel: #121a2f;
    --border: #24304d;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --teal: #2dd4bf;
    --lavender: #a78bfa;
    --gold: #fbbf24;
    --coral: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 24px; background: var(--bg); color: var(--text);
    font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  }}
  .container {{ max-width: 1180px; margin: 0 auto; }}
  header {{
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
    border-bottom: 1px solid var(--border); padding-bottom: 16px; margin-bottom: 20px;
  }}
  h1 {{ margin: 0; font-size: 1.6rem; color: var(--teal); }}
  .subtitle {{ color: var(--muted); font-size: 0.92rem; margin-top: 4px; }}
  .kpi-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 12px; margin-bottom: 20px;
  }}
  .kpi {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px;
  }}
  .kpi .val {{ font-size: 1.5rem; font-weight: 700; color: var(--gold); }}
  .kpi .lbl {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .panel {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 18px; margin-bottom: 20px;
  }}
  .panel h2 {{ margin: 0 0 12px 0; font-size: 1.1rem; color: var(--lavender); }}
  .filters {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }}
  .btn {{
    background: #1a2440; color: var(--text); border: 1px solid var(--border);
    padding: 6px 12px; border-radius: 999px; cursor: pointer; font-size: 0.82rem;
  }}
  .btn.active {{ border-color: var(--teal); color: var(--teal); background: rgba(45,212,191,0.12); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
  th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--muted); font-weight: 600; font-size: 0.78rem; text-transform: uppercase; }}
  tr.bridge-row {{ cursor: pointer; }}
  tr.bridge-row:hover {{ background: rgba(167,139,250,0.08); }}
  .num {{ font-variant-numeric: tabular-nums; font-weight: 700; color: var(--teal); }}
  .muted {{ color: var(--muted); font-size: 0.8rem; }}
  .bridge-cell {{ color: var(--gold); font-weight: 600; }}
  .badge {{ padding: 3px 8px; border-radius: 6px; font-size: 0.74rem; font-weight: 700; }}
  .badge-verified {{ background: rgba(45,212,191,0.16); color: var(--teal); border: 1px solid rgba(45,212,191,0.4); }}
  .badge-hypo {{ background: rgba(251,191,36,0.15); color: var(--gold); border: 1px solid rgba(251,191,36,0.4); }}
  .badge-rejected {{ background: rgba(248,113,113,0.15); color: var(--coral); border: 1px solid rgba(248,113,113,0.4); }}
  svg {{ width: 100%; height: auto; display: block; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>Connect the Dots — Ego-Hypergraph Bridge Dossier</h1>
      <div class="subtitle">Run <code>{html.escape(passport.run_id)}</code> &middot; Seed {passport.seed} &middot; Digest <code>{html.escape(passport.digest[:16])}</code></div>
    </div>
    <div class="subtitle">Read-Only Auditable Research Passport</div>
  </header>

  <div class="kpi-grid">
    <div class="kpi"><div class="val">{passport.corpus_size}</div><div class="lbl">Papers Ingested</div></div>
    <div class="kpi"><div class="val">{len(passport.nodes)}</div><div class="lbl">Typed Nodes</div></div>
    <div class="kpi"><div class="val">{len(passport.hyperedges)}</div><div class="lbl">Role Hyperedges</div></div>
    <div class="kpi"><div class="val">{len(passport.aliases)}</div><div class="lbl">Candidate Aliases</div></div>
    <div class="kpi"><div class="val">{sum(1 for b in passport.bridges if b.status == BridgeStatus.VERIFIED_BRIDGE)}</div><div class="lbl">Verified Bridges</div></div>
  </div>

  <div class="panel">
    <h2>Ego-Hypergraph Spotlight (High-Specificity Bridge vs. Demoted Hub)</h2>
    <svg viewBox="0 0 920 230" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#2dd4bf" />
        </marker>
      </defs>
      <rect x="24" y="34" width="220" height="74" rx="12" fill="#17223b" stroke="#2dd4bf" stroke-width="2" />
      <text x="134" y="64" text-anchor="middle" fill="#e2e8f0" font-size="14" font-weight="700">{v_src}</text>
      <text x="134" y="88" text-anchor="middle" fill="#94a3b8" font-size="12">{v_dom_a}</text>

      <rect x="348" y="24" width="224" height="84" rx="14" fill="#1f1b3a" stroke="#fbbf24" stroke-width="2.5" />
      <text x="460" y="58" text-anchor="middle" fill="#fbbf24" font-size="14" font-weight="700">{v_bridge}</text>
      <text x="460" y="82" text-anchor="middle" fill="#a78bfa" font-size="11">High Specificity (AA + IDF)</text>

      <rect x="676" y="34" width="220" height="74" rx="12" fill="#17223b" stroke="#2dd4bf" stroke-width="2" />
      <text x="786" y="64" text-anchor="middle" fill="#e2e8f0" font-size="14" font-weight="700">{v_tgt}</text>
      <text x="786" y="88" text-anchor="middle" fill="#94a3b8" font-size="12">{v_dom_b}</text>

      <line x1="244" y1="68" x2="344" y2="68" stroke="#2dd4bf" stroke-width="2.5" marker-end="url(#arrow)" />
      <line x1="572" y1="68" x2="672" y2="68" stroke="#2dd4bf" stroke-width="2.5" marker-end="url(#arrow)" />

      <rect x="348" y="142" width="224" height="58" rx="10" fill="#2a1620" stroke="#f87171" stroke-width="1.5" stroke-dasharray="6,4" />
      <text x="460" y="167" text-anchor="middle" fill="#f87171" font-size="13" font-weight="700">Demoted Hub: "{r_hub}"</text>
      <text x="460" y="186" text-anchor="middle" fill="#94a3b8" font-size="11">Coincidence Filter: COINCIDENCE_REJECTED</text>
    </svg>
  </div>

  <div class="panel">
    <h2>Discovered Cross-Domain Bridges</h2>
    <div class="filters">
      <button class="btn active" onclick="filterRows('ALL', this)">All ({len(passport.bridges)})</button>
      <button class="btn" onclick="filterRows('VERIFIED_BRIDGE', this)">Verified</button>
      <button class="btn" onclick="filterRows('HYPOTHESIS_CANDIDATE', this)">Hypothesis Candidate</button>
      <button class="btn" onclick="filterRows('COINCIDENCE_REJECTED', this)">Rejected Hubs</button>
    </div>
    <table>
      <thead>
        <tr><th>Status</th><th>Source</th><th>Bridge Term</th><th>Target</th><th>Specificity</th><th>Shared Motif</th></tr>
      </thead>
      <tbody id="bridge-body">
        {''.join(rows_html)}
      </tbody>
    </table>
  </div>

  <div class="panel" id="detail-panel">
    <h2>Evidence Web &amp; Proposed Validation Checks</h2>
    <div id="detail-content" class="muted">Click any bridge row above to inspect provenance, supporting/negative passages, and validation checks.</div>
  </div>
</div>

<script>
const PASSPORT = {payload_json};
function filterRows(status, btn) {{
  document.querySelectorAll('.filters .btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.bridge-row').forEach(row => {{
    row.style.display = (status === 'ALL' || row.dataset.status === status) ? '' : 'none';
  }});
}}
document.querySelectorAll('.bridge-row').forEach(row => {{
  row.addEventListener('click', () => {{
    const id = row.dataset.id;
    const audit = (PASSPORT.audits || []).find(a => a.bridge_id === id);
    const br = (PASSPORT.bridges || []).find(b => b.bridge_id === id);
    const el = document.getElementById('detail-content');
    if (!br) return;
    const checks = audit ? audit.proposed_checks.map(c => `<li>${{c}}</li>`).join('') : '';
    const supp = audit ? audit.supporting_passages.map(s => `<li>${{s}}</li>`).join('') : '';
    el.innerHTML = `
      <p><strong>${{br.source_concept}}</strong> (${{br.source_domain}}) &rarr; <strong style="color:#fbbf24">${{br.bridge_term}}</strong> &rarr; <strong>${{br.target_concept}}</strong> (${{br.target_domain}})</p>
      <p>Adamic-Adar Penalty: <code>${{br.adamic_adar_penalty}}</code> | IDF Specificity: <code>${{br.idf_specificity}}</code> | Provenance Disjoint: <code>${{audit ? audit.provenance_disjoint : 'n/a'}}</code></p>
      <p><strong>Supporting Passages</strong></p><ul>${{supp}}</ul>
      <p><strong>Proposed Validation Checks</strong></p><ul>${{checks}}</ul>
    `;
  }});
}});
</script>
</body>
</html>
"""


def render_report(passport: ResearchPassport, fmt: str = "text", no_color: bool = False, verbose: bool = False) -> str:
    fmt = fmt.lower()
    if fmt == "json":
        return json.dumps(passport.to_dict(), indent=2)
    if fmt == "jsonld":
        return json.dumps(to_jsonld(passport), indent=2)
    if fmt == "markdown":
        return format_markdown(passport)
    if fmt == "html":
        return format_html_dossier(passport)
    return format_terminal(passport, no_color=no_color, verbose=verbose)
