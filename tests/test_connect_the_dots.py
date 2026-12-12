"""Unit tests for Connect the Dots."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from connect_the_dots.cli import main as cli_main
from connect_the_dots.engine import (
    get_demo_corpus,
    ingest_corpus,
    load_corpus,
    run_pipeline,
)
from connect_the_dots.mcp_server import handle_request
from connect_the_dots.models import AliasStatus, BridgeStatus, EntityType, PaperRecord
from connect_the_dots.policy import ActionIntent, PolicyViolation, WorkspacePolicy
from connect_the_dots.reports import render_report
from connect_the_dots.storage import EventStore, to_jsonld


class TestConnectTheDots(unittest.TestCase):
    def test_ingest_preserves_candidate_aliases_and_hyperedges(self) -> None:
        records = [
            PaperRecord(
                paper_id="p1",
                title="Lake Shift",
                domain="Ecology",
                year=2020,
                authors=("A. One",),
                abstract="Test",
                concepts=("critical slowing down", "critical slowing"),
                methods=("AR(1) estimator",),
                datasets=("Lake Data",),
                findings=("Autocorrelation rises.",),
                conditions=("slowly driven nonlinear dynamical system",),
                outcomes=("early warning",),
            )
        ]
        nodes, aliases, hyperedges = ingest_corpus(records, seed=42)
        concept_nodes = [n for n in nodes if n.entity_type == EntityType.CONCEPT]
        self.assertEqual(len(concept_nodes), 2)
        self.assertTrue(any(a.status == AliasStatus.CANDIDATE_ALIAS for a in aliases))
        self.assertEqual(len(hyperedges), 1)
        self.assertEqual(hyperedges[0].method, "AR(1) estimator")
        self.assertEqual(hyperedges[0].dataset, "Lake Data")

    def test_demo_bridge_ranks_structural_bridge_above_generic_hub(self) -> None:
        passport = run_pipeline(get_demo_corpus(), seed=42)
        verified = [b for b in passport.bridges if b.status == BridgeStatus.VERIFIED_BRIDGE]
        rejected = [b for b in passport.bridges if b.status == BridgeStatus.COINCIDENCE_REJECTED]
        self.assertGreater(len(verified), 0)
        self.assertGreater(len(rejected), 0)
        top_verified = verified[0]
        self.assertIn(top_verified.bridge_term.lower(), {"critical slowing down", "lag-1 autocorrelation", "ar(1) rolling window estimator"})
        rejected_hubs = [r for r in rejected if r.bridge_term.lower() in {"optimization", "accuracy"}]
        self.assertGreater(len(rejected_hubs), 0)
        self.assertGreater(top_verified.specificity_score, rejected_hubs[0].specificity_score)

    def test_deterministic_digest(self) -> None:
        p1 = run_pipeline(get_demo_corpus(), seed=42)
        p2 = run_pipeline(get_demo_corpus(), seed=42)
        self.assertEqual(p1.digest, p2.digest)
        self.assertEqual(len(p1.digest), 64)

    def test_policy_read_only_and_path_containment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy = WorkspacePolicy(workspace_root=root, allow_writes=False)
            intent = ActionIntent.create("write", root / "out.txt", "hello", dry_run=False)
            with self.assertRaises(PolicyViolation):
                policy.authorize_write(intent, "hello")

            outside = root.parent / "escape.txt"
            with self.assertRaises(PolicyViolation):
                policy.contain_path(outside)

            write_policy = WorkspacePolicy(workspace_root=root, allow_writes=True)
            with self.assertRaises(PolicyViolation):
                write_policy.authorize_write(intent, "tampered")
            authorized = write_policy.authorize_write(intent, "hello")
            self.assertEqual(authorized, (root / "out.txt").resolve())

    def test_sqlite_wal_and_jsonld(self) -> None:
        passport = run_pipeline(get_demo_corpus(), seed=42)
        jld = to_jsonld(passport)
        self.assertIn("@context", jld)
        self.assertIn("@graph", jld)
        self.assertEqual(jld["@type"], "dots:ResearchPassport")

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "events.db"
            store = EventStore(db_path)
            digest = store.append(passport.run_id, "test_run", {"count": len(passport.bridges)})
            self.assertEqual(len(digest), 64)
            events = store.list_events(passport.run_id)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0]["event_type"], "test_run")

    def test_reports_all_formats(self) -> None:
        passport = run_pipeline(get_demo_corpus(), seed=42)
        for fmt in ("text", "json", "jsonld", "markdown", "html"):
            out = render_report(passport, fmt=fmt, no_color=True, verbose=True)
            self.assertTrue(len(out) > 100)
        html_out = render_report(passport, fmt="html")
        self.assertIn("Ego-Hypergraph Bridge Dossier", html_out)
        self.assertIn("<svg", html_out)

    def test_mcp_server_protocol(self) -> None:
        init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "connect-the-dots")
        tools_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = {t["name"] for t in tools_resp["result"]["tools"]}
        self.assertIn("dots_demo", names)
        self.assertIn("dots_bridge", names)
        call_resp = handle_request(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "dots_doctor", "arguments": {}}}
        )
        text = call_resp["result"]["content"][0]["text"]
        self.assertEqual(json.loads(text)["status"], "ok")

    def test_cli_subcommands(self) -> None:
        self.assertEqual(cli_main(["--no-color", "--quiet", "doctor"]), 0)
        self.assertEqual(cli_main(["--dry-run", "--quiet", "demo"]), 0)
        self.assertEqual(cli_main(["--quiet", "verify"]), 0)
        self.assertEqual(cli_main(["--quiet", "explain"]), 0)
        sample = ROOT / "skills" / "dots" / "assets" / "sample-corpus.json"
        records = load_corpus(sample)
        self.assertEqual(len(records), 2)


if __name__ == "__main__":
    unittest.main()
