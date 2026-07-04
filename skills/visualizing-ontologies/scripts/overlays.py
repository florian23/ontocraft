"""Load CQ-coverage and reviewer-finding overlays from paired ontocraft docs."""
from __future__ import annotations

import re
from pathlib import Path


def derive_slug(ttl_path: str, explicit: str | None) -> str:
    if explicit:
        return explicit
    stem = Path(ttl_path).stem            # basename without .ttl
    for suffix in ("-tbox", "-abox", "-shapes"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    return stem


def discover_doc(project_root: Path, slug: str, kind: str) -> Path | None:
    folder = Path(project_root) / "docs" / "ontocraft" / kind
    if not folder.is_dir():
        return None
    hits = sorted(folder.glob(f"*-{slug}-{kind}.md"))
    return hits[0] if len(hits) == 1 else None


_CQ_RE = re.compile(r"\bCQ-\d+\b")


def parse_cqs(design_md_path: str) -> list[dict]:
    text = Path(design_md_path).read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        m = _CQ_RE.search(line)
        if m:
            out.append({"id": m.group(0), "text": line.strip("-* ").strip()})
    return out


def _local_names(curie_or_id: str) -> str:
    tail = curie_or_id.split("#")[-1].split("/")[-1]
    return tail.split(":")[-1]


def apply_cqs(nodes: list[dict], cqs: list[dict]) -> None:
    """Conservative mapping: a CQ maps to a node only if the node's local name
    appears as a whole word in the CQ text."""
    for n in nodes:
        local = _local_names(n["curie"])
        if not local:
            continue
        word = re.compile(rf"\b{re.escape(local)}\b")
        for cq in cqs:
            if word.search(cq["text"]) and cq["id"] not in n["cqs"]:
                n["cqs"].append(cq["id"])
