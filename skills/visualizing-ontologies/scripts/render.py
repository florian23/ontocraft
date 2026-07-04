"""Assemble a single self-contained HTML viewer from a model + assets."""
from __future__ import annotations

import json
from pathlib import Path

_VENDOR_ORDER = ["dagre.min.js", "cytoscape.min.js", "cytoscape-dagre.min.js", "cytoscape-svg.min.js"]


def render(model: dict, assets_dir: Path) -> str:
    assets_dir = Path(assets_dir)
    template = (assets_dir / "viewer-template.html").read_text(encoding="utf-8")
    css = (assets_dir / "viewer-app.css").read_text(encoding="utf-8")
    app_js = (assets_dir / "viewer-app.js").read_text(encoding="utf-8")

    vendor_parts = []
    for name in _VENDOR_ORDER:
        f = assets_dir / "vendor" / name
        if f.exists():
            vendor_parts.append(f.read_text(encoding="utf-8"))
    vendor_js = "\n".join(vendor_parts)

    # Escape "</" so an ontology comment containing "</script>" cannot break out
    # of the inline <script>. "<\/" is valid inside a JS-embedded JSON literal.
    data_json = json.dumps(model, ensure_ascii=False).replace("</", "<\\/")

    # Order matters: inject JS/CSS bodies before data so a "/*{{...}}*/" inside
    # them (there are none, but be safe) can't collide.
    return (template
            .replace("/*{{APP_CSS}}*/", css)
            .replace("/*{{VENDOR_JS}}*/", vendor_js)
            .replace("/*{{APP_JS}}*/", app_js)
            .replace("/*{{DATA_JSON}}*/", data_json))
