"""CLI entrypoint for Connect the Dots (`dots`)."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Sequence

from . import ALIAS, SKILL_NAME, __version__
from .engine import (
    find_bridges,
    get_demo_corpus,
    ingest_corpus,
    load_corpus,
    run_pipeline,
    validate_bridges,
)
from .mcp_server import serve_stdio
from .models import BridgeStatus
from .policy import ActionIntent, PolicyViolation, WorkspacePolicy
from .reports import render_report
from .storage import EventStore


def _load_config(config_path: str | None) -> dict:
    if not config_path:
        return {}
    p = Path(config_path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _emit_output(text: str, output_path: str | None, dry_run: bool, policy: WorkspacePolicy, quiet: bool) -> None:
    if output_path:
        if dry_run:
            if not quiet:
                print(f"[dry-run] Would write {len(text)} bytes to {output_path} (no files touched).")
            return
        intent = ActionIntent.create("write_report", output_path, text, dry_run=False)
        write_policy = WorkspacePolicy(workspace_root=policy.workspace_root, allow_writes=True)
        resolved = write_policy.authorize_write(intent, text)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(text, encoding="utf-8")
        if not quiet:
            print(f"Wrote dossier to {resolved}")
        return
    if not quiet:
        print(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=ALIAS,
        description="Connect the Dots — Find cross-domain scientific connections that keyword search misses.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} ({SKILL_NAME})")
    parser.add_argument("--config", help="Path to optional JSON configuration file.")
    parser.add_argument("--output", "-o", help="Write formatted report to a file inside workspace.")
    parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json", "jsonld", "markdown", "html"],
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="Include alias audit and extra diagnostics.")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress stdout output except errors.")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without writing files or DB logs.")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors in terminal output.")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check runtime environment, stdlib dependencies, and corkboard readiness.")

    p_demo = sub.add_parser("demo", help="Run the curated Ecology + Queueing + Consensus discovery fixture.")
    p_demo.add_argument("--seed", type=int, default=42, help="Deterministic seed (default: 42).")
    p_demo.add_argument("--db", help="Optional SQLite WAL event log path.")

    p_inspect = sub.add_parser("inspect", help="Inspect corpus entities, domains, and candidate aliases.")
    p_inspect.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")

    p_ingest = sub.add_parser("ingest", help="Ingest corpus into typed nodes, aliases, and role hyperedges.")
    p_ingest.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")
    p_ingest.add_argument("--seed", type=int, default=42)

    p_bridge = sub.add_parser("bridge", help="Run Swanson-style ABC bridge finder with hub penalties.")
    p_bridge.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")
    p_bridge.add_argument("--min-specificity", type=float, default=0.0)
    p_bridge.add_argument("--seed", type=int, default=42)

    p_explain = sub.add_parser("explain", help="Explain a specific bridge or top verified bridge.")
    p_explain.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")
    p_explain.add_argument("--bridge-id", help="Specific bridge_id to explain.")

    p_validate = sub.add_parser("validate", help="Run Coincidence Filter & Evidence Web audit on bridges.")
    p_validate.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")

    p_verify = sub.add_parser("verify", help="Verify deterministic ResearchPassport digest reproducibility.")
    p_verify.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")
    p_verify.add_argument("--seed", type=int, default=42)

    p_export = sub.add_parser("export", help="Export auditable Research Passport dossier.")
    p_export.add_argument("--input", "-i", help="Corpus JSON/JSONL path (defaults to curated demo).")
    p_export.add_argument("--seed", type=int, default=42)

    sub.add_parser("mcp", help="Start stdio MCP 2026 JSON-RPC 2.0 server.")

    p_host = sub.add_parser("install-host", help="Print or preview host integration snippet.")
    p_host.add_argument("host", choices=["claude", "antigravity", "codex"], help="Target agent host.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    policy = WorkspacePolicy(allow_writes=False)

    try:
        cfg = _load_config(args.config)
    except Exception as exc:
        print(f"Error loading config: {exc}", file=sys.stderr)
        return 2

    seed = getattr(args, "seed", cfg.get("seed", 42))

    if args.command == "doctor":
        info = {
            "skill": SKILL_NAME,
            "alias": ALIAS,
            "version": __version__,
            "python": platform.python_version(),
            "stdlib_only_core": True,
            "read_only_default": True,
            "status": "Corkboard ready. Zero third-party dependencies required.",
        }
        if args.format == "json":
            _emit_output(json.dumps(info, indent=2), args.output, args.dry_run, policy, args.quiet)
        elif not args.quiet:
            prefix = "" if args.no_color else "\033[1;36m"
            reset = "" if args.no_color else "\033[0m"
            print(f"{prefix}CONNECT THE DOTS :: Doctor{reset}")
            for k, v in info.items():
                print(f"  {k}: {v}")
        return 0

    if args.command == "mcp":
        return serve_stdio()

    if args.command == "install-host":
        snippets = {
            "claude": "claude plugin marketplace add himanshu5trpth/connect-the-dots && claude plugin install connect-the-dots",
            "antigravity": "Install from .agents/plugins/marketplace.json or skills/dots/SKILL.md in Antigravity.",
            "codex": "Add skills/dots/SKILL.md or run `dots mcp` as an MCP stdio server in Codex.",
        }
        if not args.quiet:
            print(f"[{args.host}] {snippets[args.host]}")
        return 0

    try:
        input_path = getattr(args, "input", None)
        records = load_corpus(policy.contain_path(input_path)) if input_path else get_demo_corpus()
    except (PolicyViolation, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    if args.command in {"demo", "bridge", "validate", "export"}:
        min_spec = float(getattr(args, "min_specificity", 0.0))
        passport = run_pipeline(records, seed=seed, min_specificity=min_spec)
        db_path = getattr(args, "db", None)
        if db_path and not args.dry_run:
            resolved_db = policy.contain_path(db_path)
            store = EventStore(resolved_db)
            store.append(passport.run_id, "pipeline_run", {"digest": passport.digest, "bridges": len(passport.bridges)})
        rendered = render_report(passport, fmt=args.format, no_color=args.no_color, verbose=args.verbose)
        _emit_output(rendered, args.output, args.dry_run, policy, args.quiet)
        return 0

    if args.command == "ingest":
        nodes, aliases, hyperedges = ingest_corpus(records, seed=seed)
        payload = {
            "nodes": [n.to_dict() for n in nodes],
            "aliases": [a.to_dict() for a in aliases],
            "hyperedges": [h.to_dict() for h in hyperedges],
        }
        _emit_output(json.dumps(payload, indent=2), args.output, args.dry_run, policy, args.quiet)
        return 0

    if args.command == "inspect":
        nodes, aliases, hyperedges = ingest_corpus(records, seed=seed)
        summary = {
            "papers": len(records),
            "domains": sorted({r.domain for r in records}),
            "nodes": len(nodes),
            "hyperedges": len(hyperedges),
            "candidate_aliases": [a.to_dict() for a in aliases],
        }
        _emit_output(json.dumps(summary, indent=2), args.output, args.dry_run, policy, args.quiet)
        return 0

    if args.command == "explain":
        passport = run_pipeline(records, seed=seed)
        target_id = getattr(args, "bridge_id", None)
        br = next((b for b in passport.bridges if b.bridge_id == target_id), None) if target_id else (
            next((b for b in passport.bridges if b.status == BridgeStatus.VERIFIED_BRIDGE), None)
            or (passport.bridges[0] if passport.bridges else None)
        )
        if not br:
            print("No bridges found in corpus.", file=sys.stderr)
            return 1
        audit = next((a for a in passport.audits if a.bridge_id == br.bridge_id), None)
        payload = {"bridge": br.to_dict(), "audit": audit.to_dict() if audit else None}
        _emit_output(json.dumps(payload, indent=2), args.output, args.dry_run, policy, args.quiet)
        return 0

    if args.command == "verify":
        p1 = run_pipeline(records, seed=seed)
        p2 = run_pipeline(records, seed=seed)
        ok = p1.digest == p2.digest
        result = {"deterministic": ok, "run_id": p1.run_id, "digest": p1.digest}
        _emit_output(json.dumps(result, indent=2), args.output, args.dry_run, policy, args.quiet)
        return 0 if ok else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
