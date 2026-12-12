"""Stdio MCP 2026 JSON-RPC 2.0 server for Connect the Dots."""

from __future__ import annotations

import json
import sys
from typing import Any

from . import __version__
from .engine import get_demo_corpus, load_corpus, run_pipeline
from .policy import WorkspacePolicy
from .storage import to_jsonld

TOOLS = [
    {
        "name": "dots_demo",
        "description": "Run the curated cross-domain demo (Ecology, Queueing, Consensus) and return the ResearchPassport.",
        "inputSchema": {
            "type": "object",
            "properties": {"seed": {"type": "integer", "default": 42}},
        },
    },
    {
        "name": "dots_bridge",
        "description": "Discover Swanson-style cross-domain bridges from a JSON/JSONL corpus path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "corpus_path": {"type": "string"},
                "min_specificity": {"type": "number", "default": 0.0},
                "seed": {"type": "integer", "default": 42},
            },
            "required": ["corpus_path"],
        },
    },
    {
        "name": "dots_export_jsonld",
        "description": "Export the demo or corpus ResearchPassport as canonical JSON-LD 1.1.",
        "inputSchema": {
            "type": "object",
            "properties": {"corpus_path": {"type": "string"}},
        },
    },
    {
        "name": "dots_doctor",
        "description": "Verify Python runtime, policy guardrails, and engine readiness.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def handle_request(req: dict[str, Any], policy: WorkspacePolicy | None = None) -> dict[str, Any] | None:
    policy = policy or WorkspacePolicy()
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2026-01-01",
                "serverInfo": {"name": "connect-the-dots", "version": __version__},
                "capabilities": {"tools": {}, "resources": {}},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": "dots://demo/passport.jsonld",
                        "name": "Demo Research Passport (JSON-LD)",
                        "mimeType": "application/ld+json",
                    }
                ]
            },
        }

    if method == "resources/read":
        uri = params.get("uri", "")
        if uri == "dots://demo/passport.jsonld":
            passport = run_pipeline(get_demo_corpus())
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/ld+json",
                            "text": json.dumps(to_jsonld(passport), indent=2),
                        }
                    ]
                },
            }
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource: {uri}"}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "dots_doctor":
                payload = {"status": "ok", "version": __version__, "read_only_default": not policy.allow_writes}
            elif name == "dots_demo":
                passport = run_pipeline(get_demo_corpus(), seed=int(args.get("seed", 42)))
                payload = passport.to_dict()
            elif name == "dots_bridge":
                cpath = policy.contain_path(args["corpus_path"])
                records = load_corpus(cpath)
                passport = run_pipeline(
                    records,
                    seed=int(args.get("seed", 42)),
                    min_specificity=float(args.get("min_specificity", 0.0)),
                )
                payload = passport.to_dict()
            elif name == "dots_export_jsonld":
                cpath = args.get("corpus_path")
                records = load_corpus(policy.contain_path(cpath)) if cpath else get_demo_corpus()
                payload = to_jsonld(run_pipeline(records))
            else:
                return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}]},
            }
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio() -> int:
    """Run blocking stdio JSON-RPC 2.0 loop."""
    policy = WorkspacePolicy(allow_writes=False)
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(req, policy=policy)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
