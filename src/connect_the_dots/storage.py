"""SQLite WAL event log and canonical JSON-LD export for Connect the Dots."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ResearchPassport


class EventStore:
    """Append-only SQLite WAL event log for neurosymbolic discovery runs."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    digest TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def append(self, run_id: str, event_type: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc).isoformat()
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO events (run_id, event_type, created_at, payload_json, digest) VALUES (?, ?, ?, ?, ?)",
                (run_id, event_type, now, canonical, digest),
            )
            conn.commit()
        finally:
            conn.close()
        return digest

    def list_events(self, run_id: str | None = None) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            if run_id:
                rows = conn.execute(
                    "SELECT id, run_id, event_type, created_at, payload_json, digest FROM events WHERE run_id = ? ORDER BY id",
                    (run_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, run_id, event_type, created_at, payload_json, digest FROM events ORDER BY id"
                ).fetchall()
        finally:
            conn.close()
        return [
            {
                "id": r[0],
                "run_id": r[1],
                "event_type": r[2],
                "created_at": r[3],
                "payload": json.loads(r[4]),
                "digest": r[5],
            }
            for r in rows
        ]


def to_jsonld(passport: ResearchPassport) -> dict[str, Any]:
    """Export a ResearchPassport as canonical JSON-LD 1.1."""
    graph: list[dict[str, Any]] = []
    for node in passport.nodes:
        graph.append(
            {
                "@id": f"dots:node/{node.node_id}",
                "@type": f"dots:{node.entity_type.value}",
                "rdfs:label": node.label,
                "dots:domains": sorted(node.domains),
                "dots:paperIds": sorted(node.paper_ids),
            }
        )
    for edge in passport.hyperedges:
        graph.append(
            {
                "@id": f"dots:hyperedge/{edge.edge_id}",
                "@type": "dots:RoleTypedHyperedge",
                "dots:paperId": edge.paper_id,
                "dots:domain": edge.domain,
                "dots:method": edge.method,
                "dots:dataset": edge.dataset,
                "dots:condition": edge.condition,
                "dots:outcome": edge.outcome,
                "dots:finding": edge.finding,
            }
        )
    for bridge in passport.bridges:
        graph.append(
            {
                "@id": f"dots:bridge/{bridge.bridge_id}",
                "@type": "dots:SwansonBridge",
                "dots:sourceConcept": bridge.source_concept,
                "dots:sourceDomain": bridge.source_domain,
                "dots:bridgeTerm": bridge.bridge_term,
                "dots:targetConcept": bridge.target_concept,
                "dots:targetDomain": bridge.target_domain,
                "dots:specificityScore": round(bridge.specificity_score, 4),
                "dots:adamicAdarPenalty": round(bridge.adamic_adar_penalty, 4),
                "dots:idfSpecificity": round(bridge.idf_specificity, 4),
                "dots:status": bridge.status.value,
                "dots:sharedMotif": bridge.shared_motif,
            }
        )

    doc = {
        "@context": {
            "dots": "https://w3id.org/connect-the-dots/vocab#",
            "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
            "xsd": "http://www.w3.org/2001/XMLSchema#",
        },
        "@id": f"dots:passport/{passport.run_id}",
        "@type": "dots:ResearchPassport",
        "dots:seed": passport.seed,
        "dots:corpusSize": passport.corpus_size,
        "dots:domains": list(passport.domains),
        "dots:digest": passport.digest,
        "@graph": graph,
    }
    return doc
