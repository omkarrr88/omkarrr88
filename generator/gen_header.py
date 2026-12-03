#!/usr/bin/env python3
"""
Hero header for the GitHub profile.

Layout (920x210, transparent so it floats on GitHub's own background):
  eyebrow  ·  shimmering gradient name  ·  typed rotating highlight  ·  meta row

Animation rules (learned from shipped bugs — see repo history):
  * Typing is a char-stepped clip-path reveal, not a fade.
  * The cursor moves with a CSS translate; it has NO transform attribute,
    so the keyframes cannot clobber its positioning.
  * The name shimmer is SMIL on the gradient (attribute-level), not CSS.
  * Without animation (reduced motion, static renderers) the base state
    shows phrase 0 in full and hides the rest.

Contract:
  render(data, out_path)          orchestrator interface (data unused)
  --out PATH                      CLI output path (default profile/header.svg)
  --no-animations                 static render (phrase 0 only)
"""

import argparse
import os
import xml.dom.minidom
from typing import List, Tuple

from theme import FONT, MONO, PALETTE, esc, text_width

WIDTH, HEIGHT = 920, 210
CX = WIDTH // 2

# Plain characters only — esc() is applied at render time. Keep each under
# ~48 chars so the typed line never crowds the card edges.
PHRASES: Tuple[str, ...] = (
    "Full Stack Engineer @ Riamona",
    "7th of 31,000+ teams · Meta PyTorch Hackathon",
    "4 top-10 hackathon finishes in 2026",
    "Co-author · Springer Nature paper, accepted",
    "Multi-tenant SaaS, shipped end to end",
    "TypeScript · Python · React · NestJS · LLMs",
)

PHRASE_SIZE = 15
MONO_ADVANCE = 0.6          # em advance of common monospace fonts
TYPE_PER_CHAR = 0.055       # seconds
DELETE_PER_CHAR = 0.025
HOLD = 1.7
GAP = 0.35
PHRASE_Y = 136

PIN = "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z"


def _phrase_width(phrase: str) -> float:
    return len(phrase) * PHRASE_SIZE * MONO_ADVANCE


def _timeline() -> Tuple[float, List[Tuple[float, float, float, float]]]:
    """Per phrase: (start, typed, hold_end, deleted) in seconds; plus total."""
    t = 0.0
    slots = []
    for phrase in PHRASES:
        n = len(phrase)
        start = t
        typed = start + n * TYPE_PER_CHAR
        hold_end = typed + HOLD
        deleted = hold_end + n * DELETE_PER_CHAR
        slots.append((start, typed, hold_end, deleted))
        t = deleted + GAP
    return t, slots


def _pct(seconds: float, total: float) -> str:
    return f"{seconds / total * 100:.3f}%"


def _phrase_css(total: float, slots) -> List[str]:
    """Clip-path typing keyframes per phrase + one keyframes for the cursor."""
    rules: List[str] = []
    hidden, shown = "inset(0 100% 0 0)", "inset(0 0 0 0)"
    for i, (phrase, (start, typed, hold_end, deleted)) in enumerate(zip(PHRASES, slots)):
        n = len(phrase)
        frames = [f"0% {{ clip-path: {hidden}; }}"]
        if start > 0:
            frames.append(f"{_pct(start, total)} {{ clip-path: {hidden}; animation-timing-function: steps({n}, end); }}")
        else:
            frames[0] = f"0% {{ clip-path: {hidden}; animation-timing-function: steps({n}, end); }}"
        frames += [
            f"{_pct(typed, total)} {{ clip-path: {shown}; }}",
            f"{_pct(hold_end, total)} {{ clip-path: {shown}; animation-timing-function: steps({n}, end); }}",
            f"{_pct(deleted, total)} {{ clip-path: {hidden}; }}",
            f"100% {{ clip-path: {hidden}; }}",
        ]
        rules.append(f"@keyframes ph{i} {{ {' '.join(frames)} }}")
        rules.append(f".ph{i} {{ animation: ph{i} {total:.2f}s linear infinite; }}")

    # Cursor: rides the leading edge of whichever phrase is typing.
    frames = []
    for phrase, (start, typed, hold_end, deleted) in zip(PHRASES, slots):
        n = len(phrase)
        left = CX - _phrase_width(phrase) / 2 + 2
        right = CX + _phrase_width(phrase) / 2 + 4
        frames += [
            f"{_pct(start, total)} {{ transform: translateX({left:.1f}px); animation-timing-function: steps({n}, end); }}",
            f"{_pct(typed, total)} {{ transform: translateX({right:.1f}px); }}",
            f"{_pct(hold_end, total)} {{ transform: translateX({right:.1f}px); animation-timing-function: steps({n}, end); }}",
            # step-end: snap to the next phrase's start instead of sliding across the gap
            f"{_pct(deleted, total)} {{ transform: translateX({left:.1f}px); animation-timing-function: step-end; }}",
        ]
    last_left = CX - _phrase_width(PHRASES[-1]) / 2 + 2
    frames.append(f"100% {{ transform: translateX({last_left:.1f}px); }}")
    rules.append(f"@keyframes cur {{ {' '.join(frames)} }}")
    rules.append(f".cur {{ animation: cur {total:.2f}s linear infinite; }}")
    return rules


def _meta_row() -> str:
    """Availability pill + location, centred as one group."""
    avail = "Open to full-time, freelance & contract work"
    place = "Navi Mumbai, India"
    size = 12.5
    avail_w = text_width(avail, size)
    place_w = text_width(place, size)
    # dot(8) gap(8) avail  gap(14) divider gap(14)  pin(12) gap(6) place
    total_w = 16 + avail_w + 28 + 18 + place_w
    x = CX - total_w / 2
    y = 186
    parts = [
        f'<circle class="pulse" cx="{x + 4:.1f}" cy="{y - 4.5}" r="4" fill="{PALETTE["green"]}"/>',
        f'<circle class="ring" cx="{x + 4:.1f}" cy="{y - 4.5}" r="7.5" fill="none" stroke="{PALETTE["green"]}" stroke-width="1"/>',
        f'<text x="{x + 16:.1f}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="600" fill="{PALETTE["text"]}">{esc(avail)}</text>',
    ]
    x += 16 + avail_w + 14
    parts.append(f'<line x1="{x:.1f}" y1="{y - 12}" x2="{x:.1f}" y2="{y + 2}" stroke="{PALETTE["border"]}" stroke-width="1"/>')
    x += 14
    parts.append(
        f'<g transform="translate({x:.1f},{y - 13}) scale(0.6)"><path d="{PIN}" fill="{PALETTE["red"]}"/></g>'
    )
    parts.append(
        f'<text x="{x + 18:.1f}" y="{y}" font-family="{FONT}" font-size="{size}" fill="{PALETTE["text"]}">{esc(place)}</text>'
    )
    return "\n".join(parts)


def build_header_svg(include_animations: bool = True) -> str:
    total, slots = _timeline()
    css: List[str] = [
        "@keyframes blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }",
        "@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.55; } }",
        "@keyframes ring { 0% { opacity: 0.7; } 70%, 100% { opacity: 0; } }",
        ".blink { animation: blink 1s step-end infinite; }",
        ".pulse { animation: pulse 2s ease-in-out infinite; }",
        ".ring { animation: ring 2s ease-out infinite; }",
    ]
    if include_animations:
        css += _phrase_css(total, slots)
        css.append("@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }")
    else:
        css = [".ring { opacity: 0; }"]

    blue, purple, cyan = PALETTE["blue"], PALETTE["purple"], PALETTE["cyan"]
    name_size = 44
    name_w = text_width("Omkar Kadam", name_size)

    parts = [
        f'<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Omkar Kadam — Full-stack and ML engineer">',
        f"<style>{chr(10).join(css)}</style>",
        "<defs>",
        # Name fill: blue → cyan → purple, swept slowly left-right (SMIL).
        f'<linearGradient id="nameFill" gradientUnits="userSpaceOnUse" spreadMethod="reflect" x1="{CX - name_w / 2:.0f}" y1="0" x2="{CX + name_w / 2:.0f}" y2="0">',
        f'<stop offset="0" stop-color="{blue}"/><stop offset="0.5" stop-color="{cyan}"/><stop offset="1" stop-color="{purple}"/>',
        (
            f'<animateTransform attributeName="gradientTransform" type="translate" values="-{name_w / 2:.0f} 0; {name_w / 2:.0f} 0; -{name_w / 2:.0f} 0" dur="9s" repeatCount="indefinite"/>'
            if include_animations else ""
        ),
        "</linearGradient>",
        '<linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">',
        f'<stop offset="0" stop-color="{blue}" stop-opacity="0"/><stop offset="0.5" stop-color="{purple}" stop-opacity="0.9"/><stop offset="1" stop-color="{cyan}" stop-opacity="0"/>',
        "</linearGradient>",
        "</defs>",
        # Corner code glyphs
        f'<text x="20" y="44" font-family="{MONO}" font-size="20" fill="{PALETTE["border"]}">&lt;/&gt;</text>',
        f'<text x="{WIDTH - 46}" y="44" font-family="{MONO}" font-size="20" fill="{PALETTE["border"]}">{{ }}</text>',
        # Eyebrow
        f'<text x="{CX}" y="34" text-anchor="middle" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{PALETTE["muted"]}">HI, I&apos;M</text>',
        # Name (spreadMethod reflect keeps the swept gradient continuous)
        f'<text x="{CX}" y="82" text-anchor="middle" font-family="{FONT}" font-size="{name_size}" font-weight="800" fill="url(#nameFill)">Omkar Kadam</text>',
        f'<rect x="{CX - 170}" y="96" width="340" height="2" rx="1" fill="url(#rule)"/>',
    ]

    # Typed phrases (phrase 0 visible by default; others clipped until animated)
    for i, phrase in enumerate(PHRASES):
        base = "" if i == 0 else ' style="clip-path: inset(0 100% 0 0);"'
        cls = f' class="ph{i}"' if include_animations else ""
        if not include_animations and i > 0:
            continue
        parts.append(
            f'<text{cls}{base} x="{CX}" y="{PHRASE_Y}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="{PHRASE_SIZE}" fill="{cyan}">{esc(phrase)}</text>'
        )

    # Cursor: positioned only by CSS translate (x=0), parked after phrase 0 by default
    park = CX + _phrase_width(PHRASES[0]) / 2 + 4
    cursor_cls = ' class="cur"' if include_animations else ""
    parts.append(
        f'<g class="blink"><rect{cursor_cls} x="0" y="{PHRASE_Y - 15}" width="2.5" height="19" '
        f'fill="{blue}" style="transform: translateX({park:.1f}px);"/></g>'
    )

    parts.append(_meta_row())
    parts.append("</svg>")
    return "\n".join(p for p in parts if p)


def generate_header(out_path: str, include_animations: bool = True) -> None:
    svg = build_header_svg(include_animations)
    xml.dom.minidom.parseString(svg)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(svg)
    print(f"✓ Header SVG generated: {out_path}")


def render(data: dict, out_path: str) -> None:
    """Orchestrator interface (header is static content)."""
    generate_header(out_path, include_animations=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the animated hero header SVG")
    parser.add_argument("--mock", action="store_true", help="Accepted for CLI parity; header needs no data")
    parser.add_argument("--out", type=str, default="profile/header.svg")
    parser.add_argument("--no-animations", action="store_true", help="Static render (phrase 0 only)")
    args = parser.parse_args()
    generate_header(args.out, include_animations=not args.no_animations)


if __name__ == "__main__":
    main()
