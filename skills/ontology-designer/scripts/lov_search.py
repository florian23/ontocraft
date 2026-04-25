#!/usr/bin/env python3
"""
Linked Open Vocabularies (LOV) lookup helper.

Queries the LOV API (https://lov.linkeddata.es) to find existing classes,
properties, or vocabularies matching a search term — supports the
"reuse before you model" principle of the ontology-designer skill.

Usage:
    python lov_search.py "person"
    python lov_search.py "address" --type class
    python lov_search.py "foaf" --type vocabulary
    python lov_search.py "hasAuthor" --type property --json
"""

from __future__ import annotations

import argparse
import json
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


LOV_API = "https://lov.linkeddata.es/dataset/lov/api/v2"


def search(term: str, kind: str = "term", limit: int = 20) -> dict:
    """Query the LOV API. `kind` is one of: term, class, property, vocabulary."""
    if kind == "term":
        endpoint = f"{LOV_API}/term/search"
        params = {"q": term, "page_size": limit}
    elif kind == "class":
        endpoint = f"{LOV_API}/term/search"
        params = {"q": term, "type": "class", "page_size": limit}
    elif kind == "property":
        endpoint = f"{LOV_API}/term/search"
        params = {"q": term, "type": "property", "page_size": limit}
    elif kind == "vocabulary":
        endpoint = f"{LOV_API}/vocabulary/search"
        params = {"q": term, "page_size": limit}
    else:
        raise ValueError(f"Unknown kind: {kind}")

    url = f"{endpoint}?{urlencode(params)}"
    req = Request(url, headers={"Accept": "application/json"})
    with urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_results(data: dict, kind: str) -> str:
    lines: list[str] = []
    results = data.get("results", [])
    total = data.get("total_results", len(results))
    lines.append(f"LOV search: {total} result(s)")
    lines.append("-" * 72)
    for i, r in enumerate(results, 1):
        if kind == "vocabulary":
            uri = r.get("uri", [""])[0] if isinstance(r.get("uri"), list) else r.get("uri", "")
            prefix = r.get("prefix", [""])[0] if isinstance(r.get("prefix"), list) else r.get("prefix", "")
            title = r.get("titles", [""])
            title = title[0] if title else ""
            lines.append(f"{i:2}. [{prefix}] {title}")
            lines.append(f"     {uri}")
        else:
            uri = r.get("uri", [""])[0] if isinstance(r.get("uri"), list) else r.get("uri", "")
            label = r.get("prefixedName", [""])
            label = label[0] if label else uri
            vocab = r.get("vocabulary.prefix", [""])
            vocab = vocab[0] if vocab else ""
            term_type = r.get("type", [""])
            term_type = term_type[0] if term_type else ""
            lines.append(f"{i:2}. {label} [{term_type}] (in {vocab})")
            lines.append(f"     {uri}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Search Linked Open Vocabularies for existing terms before coining your own."
    )
    parser.add_argument("term", help="Search term (e.g. 'person', 'hasAuthor').")
    parser.add_argument(
        "--type",
        choices=["term", "class", "property", "vocabulary"],
        default="term",
        help="What to look for. Default: term (any class or property).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Max results to return. Default: 20.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit raw JSON instead of formatted text.",
    )
    args = parser.parse_args()

    try:
        data = search(args.term, args.type, args.limit)
    except Exception as exc:
        print(f"LOV API error: {exc}", file=sys.stderr)
        print(
            "If LOV is unreachable, fall back to your world knowledge "
            "and the lookup table in references/reusable-vocabularies.md.",
            file=sys.stderr,
        )
        return 2

    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(render_results(data, args.type))

    return 0


if __name__ == "__main__":
    sys.exit(main())
