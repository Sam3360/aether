"""arXiv and Crossref metadata search. Only records returned by a service are stored."""
from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ET
from typing import Any

import requests

from ..storage.db import Database, now

ATOM = "{http://www.w3.org/2005/Atom}"


def _arxiv(session: Any, query: str, limit: int) -> list[dict]:
    r = session.get("https://export.arxiv.org/api/query", timeout=30,
                    params={"search_query": " AND ".join(f"all:{w}" for w in query.split()), "max_results": limit})
    r.raise_for_status()
    out = []
    for e in ET.fromstring(r.text).findall(f"{ATOM}entry"):
        out.append({
            "identifier": e.findtext(f"{ATOM}id", "").strip(),
            "title": " ".join(e.findtext(f"{ATOM}title", "").split()),
            "authors": [a.findtext(f"{ATOM}name") for a in e.findall(f"{ATOM}author")],
            "published": e.findtext(f"{ATOM}published"),
            "abstract": " ".join(e.findtext(f"{ATOM}summary", "").split()),
            "source": "arXiv",
            "url": e.findtext(f"{ATOM}id", "").strip(),
        })
    return out


def _crossref(session: Any, query: str, limit: int) -> list[dict]:
    r = session.get("https://api.crossref.org/works", timeout=30, params={"query": query, "rows": limit})
    r.raise_for_status()
    out = []
    for i in r.json()["message"]["items"]:
        date = i.get("issued", {}).get("date-parts", [[None]])[0]
        out.append({
            "identifier": i.get("DOI", ""), "title": (i.get("title") or [""])[0],
            "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in i.get("author", [])],
            "published": "-".join(str(p) for p in date if p), "abstract": i.get("abstract"), "source": "Crossref",
            "url": f"https://doi.org/{i.get('DOI', '')}",
        })
    return out


def _ads(session: Any, query: str, limit: int) -> list[dict]:
    r = session.get("https://api.adsabs.harvard.edu/v1/search/query", timeout=30,
                    headers={"Authorization": f"Bearer {os.environ['ADS_API_TOKEN']}"},
                    params={"q": query, "rows": limit, "fl": "bibcode,title,author,pubdate,abstract"})
    r.raise_for_status()
    return [{"identifier": d["bibcode"], "title": (d.get("title") or [""])[0], "authors": d.get("author", []),
             "published": d.get("pubdate"), "abstract": d.get("abstract"), "source": "NASA ADS",
             "url": f"https://ui.adsabs.harvard.edu/abs/{d['bibcode']}"} for d in r.json()["response"]["docs"]]


def search(query: str, session: Any = None, limit: int = 5) -> dict:
    session = session or requests.Session()
    records, failures, searched = [], [], []
    sources = [("arXiv", _arxiv), ("Crossref", _crossref)]
    if os.environ.get("ADS_API_TOKEN"):
        sources.append(("NASA ADS", _ads))
    else:
        failures.append("NASA ADS not searched: ADS_API_TOKEN is not set")
    for name, fn in sources:
        try:
            records += [r for r in fn(session, query, limit) if r["identifier"] and r["title"]]
            searched.append(name)
        except (requests.RequestException, ET.ParseError, KeyError, ValueError) as exc:
            failures.append(f"{name} unavailable: {type(exc).__name__}: {exc}")
    if not searched:
        summary = "literature search unavailable; novelty cannot be assessed"
    elif not records:
        summary = f"no matching reference found in the sources searched ({', '.join(searched)})"
    else:
        summary = f"{len(records)} potentially related records from {', '.join(searched)} (not reviewed)"
    return {"query": query, "records": records, "searched": searched, "failures": failures, "summary": summary}


def store(db: Database, hypothesis_id: str, result: dict) -> None:
    for r in result["records"]:
        db.run("INSERT OR IGNORE INTO literature(identifier,title,authors,published,abstract,source,retrieved_at,url) "
               "VALUES(?,?,?,?,?,?,?,?)", r["identifier"], r["title"], json.dumps(r["authors"]), r["published"],
               r["abstract"], r["source"], now(), r.get("url"))
        lid = db.one("SELECT id FROM literature WHERE identifier=?", r["identifier"])["id"]
        db.run("INSERT OR IGNORE INTO hypothesis_literature VALUES(?,?,?)", hypothesis_id, lid,
               "keyword match; relevance not assessed")
