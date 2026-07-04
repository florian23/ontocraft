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
