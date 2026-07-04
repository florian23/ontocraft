#!/usr/bin/env python3
"""CLI: turn a .ttl ontology into one self-contained HTML viewer."""
from __future__ import annotations

import argparse
import datetime
import sys
import webbrowser
from pathlib import Path

from rdflib import Graph

import extractor
import overlays
import reasoner
import render

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _load_graph(paths: list[str]) -> Graph:
    g = Graph()
    for p in paths:
        g.parse(p, format="turtle")
    return g


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Generate a self-contained ontology viewer.")
    ap.add_argument("ttl", nargs="+", help="Turtle file(s): main ontology + optional imports")
    ap.add_argument("--out", help="Output HTML path (default docs/ontocraft/viz/<date>-<slug>-viewer.html)")
    ap.add_argument("--slug", help="Feature slug for overlay discovery + output naming")
    ap.add_argument("--no-reason", action="store_true", help="Skip the OWL-RL reasoning step")
    ap.add_argument("--project-root", default=".", help="Root to search for paired design.md/review.md")
    ap.add_argument("--open", action="store_true", help="Open the result in a browser")
    args = ap.parse_args(argv)

    try:
        g = _load_graph(args.ttl)
    except Exception as exc:                       # AC5: clear error, no partial output
        print(f"error: failed to parse Turtle: {exc}", file=sys.stderr)
        return 1

    if len(g) == 0:
        print("error: ontology is empty (no triples parsed).", file=sys.stderr)
        return 1

    inferred = set() if args.no_reason else set()
    if not args.no_reason:
        try:
            inferred = reasoner.infer_subclass(g)
        except Exception as exc:                   # AC5: reasoner failure degrades, not aborts
            print(f"warning: reasoning skipped ({exc}); emitting asserted-only view.", file=sys.stderr)

    model = extractor.build_model(g, inferred)
    model["meta"]["source"] = args.ttl[0]

    slug = overlays.derive_slug(args.ttl[0], args.slug)
    root = Path(args.project_root)
    design = overlays.discover_doc(root, slug, "design")
    review = overlays.discover_doc(root, slug, "review")
    if design:
        overlays.apply_cqs(model["nodes"], overlays.parse_cqs(str(design)))
    if review:
        overlays.apply_findings(model["nodes"], overlays.parse_findings(str(review)))
    model["meta"]["overlays"] = {"cq": bool(design), "reviewer": bool(review)}

    html = render.render(model, ASSETS)

    if args.out:
        out = Path(args.out)
    else:
        today = datetime.date.today().isoformat()
        out = root / "docs" / "ontocraft" / "viz" / f"{today}-{slug}-viewer.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    print(f"viewer written: {out}")
    print(f"overlays: CQ={'on' if design else 'off'}  reviewer={'on' if review else 'off'}")
    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
