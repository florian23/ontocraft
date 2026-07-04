"""Assemble a single self-contained HTML viewer from a model + assets."""
from __future__ import annotations

import base64
import json
from pathlib import Path

_VENDOR_ORDER = ["dagre.min.js", "cytoscape.min.js", "cytoscape-dagre.min.js", "cytoscape-svg.min.js"]

# Maps a vendored font filename stem (without .woff2) to its @font-face
# family/weight/style. Keeping this explicit (rather than guessing from the
# filename) avoids surprises if new files are dropped into vendor/fonts/.
_FONT_FACES = {
    "fraunces-400": ("Fraunces", 400, "normal"),
    "fraunces-600": ("Fraunces", 600, "normal"),
    "newsreader-400": ("Newsreader", 400, "normal"),
    "newsreader-500": ("Newsreader", 500, "normal"),
    "newsreader-400i": ("Newsreader", 400, "italic"),
    "plexmono-400": ("IBM Plex Mono", 400, "normal"),
    "plexmono-500": ("IBM Plex Mono", 500, "normal"),
}


def _build_font_css(assets_dir: Path) -> str:
    """Base64-embed every vendored woff2 as an offline @font-face rule.

    Reads assets/vendor/fonts/*.woff2 and emits one @font-face block per
    file so the generated viewer never fetches fonts.googleapis.com /
    fonts.gstatic.com at load time.
    """
    fonts_dir = assets_dir / "vendor" / "fonts"
    if not fonts_dir.exists():
        return ""

    blocks = []
    for f in sorted(fonts_dir.glob("*.woff2")):
        stem = f.stem
        family, weight, style = _FONT_FACES.get(stem, (None, None, None))
        if family is None:
            # Unknown file: skip rather than guess at family/weight, but
            # still allow future known names to be embedded without code
            # changes elsewhere.
            continue
        b64 = base64.b64encode(f.read_bytes()).decode("ascii")
        blocks.append(
            "@font-face{"
            f"font-family:'{family}';"
            f"font-weight:{weight};"
            f"font-style:{style};"
            "font-display:swap;"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2');"
            "}"
        )
    return "\n".join(blocks)


def render(model: dict, assets_dir: Path) -> str:
    assets_dir = Path(assets_dir)
    template = (assets_dir / "viewer-template.html").read_text(encoding="utf-8")
    css = (assets_dir / "viewer-app.css").read_text(encoding="utf-8")
    app_js = (assets_dir / "viewer-app.js").read_text(encoding="utf-8")
    fonts_css = _build_font_css(assets_dir)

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
            .replace("/*{{FONTS}}*/", fonts_css)
            .replace("/*{{APP_CSS}}*/", css)
            .replace("/*{{VENDOR_JS}}*/", vendor_js)
            .replace("/*{{APP_JS}}*/", app_js)
            .replace("/*{{DATA_JSON}}*/", data_json))
