"""Versioned hypothesis registry. Predictions are fixed before the test runs."""
from __future__ import annotations

import json

from ..storage.db import Database, new_id, now

STATUSES = ("PROPOSED", "UNDER_TEST", "SUPPORTED", "INCONCLUSIVE", "CONTRADICTED", "NOT_SUPPORTED", "REJECTED",
            "REQUIRES_REVIEW")  # SUPPORTED means supported by this evidence, never "discovered"
REQUIRED = ("description", "formulation", "observations", "explanations", "prediction",
            "falsification", "validation_plan", "counterarguments", "confidence")


def propose(db: Database, programme: str, subject: str, body: dict) -> str:
    if missing := [k for k in REQUIRED if k not in body]:
        raise ValueError(f"hypothesis is missing: {', '.join(missing)}")
    if row := db.one("SELECT id FROM hypotheses WHERE subject=?", subject):
        return row["id"]
    hid = new_id("HYP")
    with db.transaction():
        db.run("INSERT INTO hypotheses VALUES(?,?,?,?)", hid, programme, subject, now())
        db.run("INSERT INTO hypothesis_versions VALUES(?,1,'PROPOSED',?,?,?)", hid, json.dumps(body),
               "registered before testing", now())
    return hid


def latest(db: Database, hid: str) -> dict:
    row = db.one("SELECT * FROM hypothesis_versions WHERE hypothesis_id=? ORDER BY version DESC LIMIT 1", hid)
    if not row:
        raise KeyError(hid)
    row["body"] = json.loads(row["body"])
    return row


def revise(db: Database, hid: str, status: str, reason: str, changes: dict | None = None) -> int:
    if status not in STATUSES:
        raise ValueError(f"unknown hypothesis status {status}")
    cur = latest(db, hid)
    version = cur["version"] + 1
    db.run("INSERT INTO hypothesis_versions VALUES(?,?,?,?,?,?)", hid, version, status,
           json.dumps({**cur["body"], **(changes or {})}), reason, now())
    return version


def add_evidence(db: Database, hid: str, eid: str, supports: bool | None, note: str) -> None:
    db.run("INSERT INTO evidence(hypothesis_id,experiment_id,version,supports,note) VALUES(?,?,?,?,?)",
           hid, eid, latest(db, hid)["version"], None if supports is None else int(supports), note)


def history(db: Database, hid: str) -> dict:
    head = db.one("SELECT * FROM hypotheses WHERE id=?", hid)
    if not head:
        raise KeyError(hid)
    head["versions"] = db.all("SELECT version,status,reason,created_at,body FROM hypothesis_versions "
                              "WHERE hypothesis_id=? ORDER BY version", hid)
    for v in head["versions"]:
        v["body"] = json.loads(v["body"])
    head["evidence"] = db.all("SELECT experiment_id,version,supports,note FROM evidence WHERE hypothesis_id=?", hid)
    head["literature"] = db.all("SELECT l.identifier,l.title,l.source,h.relation FROM literature l JOIN "
                                "hypothesis_literature h ON h.literature_id=l.id WHERE h.hypothesis_id=?", hid)
    return head
