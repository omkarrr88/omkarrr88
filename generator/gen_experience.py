#!/usr/bin/env python3
"""
Experience card: the current role and the products shipped in it.

Layout (920 wide, no in-card title — the README section banner carries it):
  role row       glyph · role · company/place · period + "current" pulse
  product tiles  three tiles: name, tagline, wrapped summary, stack chips
  footer         what "end to end" means, with the delivery stack

Facts mirror the resume and omkar-kadam.vercel.app; keep them in step.
Animations are opacity-only.
"""

import argparse
import os
import sys
import xml.dom.minidom
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).parent))

from gen_projects import render_tech_chips
from theme import FONT, MONO, PALETTE, card_frame, esc, styles, text_width

WIDTH = 920
PAD = 22
GAP = 14
ROLE_H = 52
TILE_H = 196
DESC_SIZE = 12.5
DESC_LINE = 17.5
MAX_DESC_LINES = 5

BRIEFCASE = (
    "M9 3h6a2 2 0 0 1 2 2v1h3a2 2 0 0 1 2 2v4.5H2V8a2 2 0 0 1 2-2h3V5a2 2 0 0 1 2-2zm0 2v1h6V5z"
    "M2 14h8v1.5h4V14h8v5a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z"
)

Chip = Tuple[str, str, bool]   # (label, icon key, text-only)


@dataclass(frozen=True)
class Product:
    name: str
    tagline: str
    summary: str
    chips: Tuple[Chip, ...]
    accent: str


ROLE = "Full Stack Engineer"
COMPANY = "Riamona Luxury & Fashion Brands · Navi Mumbai"
PERIOD = "JAN 2026 – PRESENT"

PRODUCTS = (
    Product(
        "TraceCal 360",
        "ISO 9001 CALIBRATION · MULTI-TENANT SAAS",
        "Instrument calibration with recalls, out-of-tolerance notices, XLSX registers, "
        "AI certificate extraction, 2FA, and tenant isolation through PostgreSQL "
        "row-level security.",
        (("Next.js", "nextdotjs", False), ("PostgreSQL", "postgresql", False), ("Redis", "redis", False)),
        "blue",
    ),
    Product(
        "5Genie CRM",
        "REAL ESTATE · 12 NESTJS MICROSERVICES",
        "A multi-tenant CRM for real-estate developers: inventory, quotations, GST and RERA "
        "rules, demand letters over email and WhatsApp, and Razorpay billing.",
        (("NestJS", "nestjs", False), ("React", "react", False), ("Redis", "redis", False)),
        "purple",
    ),
    Product(
        "Buddl",
        "AI DECISION ENGINE · WEB APP",
        "Comparisons that cite a source for every value: a component library from the Figma "
        "design system, an encrypted API layer, the chat and decision screens, and an admin console.",
        (("React", "react", False), ("TypeScript", "typescript", False), ("Cloud Run", "googlecloud", False)),
        "teal",
    ),
)

FOOTER = "I write the tests, CI/CD and deployments for what I ship, across staging and production."
FOOTER_CHIPS: Tuple[Chip, ...] = (
    ("GitHub Actions", "githubactions", False),
    ("Docker", "docker", False),
    ("Railway", "railway", False),
)


def wrap(text: str, size: float, max_w: float, max_lines: int) -> List[str]:
    """Greedy word wrap by estimated pixel width; ellipsis past max_lines."""
    lines: List[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if text_width(trial, size) <= max_w:
            current = trial
        else:
            if current:  # a single over-wide first word must not leave an empty line
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;:") + "…"
    return lines


def _role_row() -> str:
    y = PAD
    accent = PALETTE["cyan"]
    gx = PAD
    period_w = text_width(PERIOD, 11) + len(PERIOD) * 1.0
    px = WIDTH - PAD - period_w
    return "\n".join([
        '<g class="tile">',
        f'<rect x="{gx}" y="{y + 4}" width="44" height="44" rx="11" fill="{accent}" fill-opacity="0.13" stroke="{accent}" stroke-opacity="0.4"/>',
        f'<g transform="translate({gx + 10},{y + 14}) scale(1)"><path d="{BRIEFCASE}" fill="{accent}" fill-rule="evenodd"/></g>',
        f'<text x="{gx + 60}" y="{y + 23}" font-family="{FONT}" font-size="18" font-weight="700" fill="{PALETTE["text"]}">{esc(ROLE)}</text>',
        f'<text x="{gx + 60}" y="{y + 43}" font-family="{FONT}" font-size="13" fill="{PALETTE["muted"]}">{esc(COMPANY)}</text>',
        f'<circle class="pulse" cx="{px - 14:.1f}" cy="{y + 19}" r="4" fill="{PALETTE["green"]}"/>',
        f'<circle class="ring" cx="{px - 14:.1f}" cy="{y + 19}" r="7.5" fill="none" stroke="{PALETTE["green"]}"/>',
        f'<text x="{WIDTH - PAD}" y="{y + 23}" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="1" fill="{accent}">{esc(PERIOD)}</text>',
        f'<text x="{WIDTH - PAD}" y="{y + 43}" text-anchor="end" font-family="{FONT}" font-size="12" fill="{PALETTE["muted"]}">3 products, end to end</text>',
        "</g>",
    ])


def _product_tile(p: Product, x: float, y: float, w: float, idx: int) -> str:
    accent = PALETTE[p.accent]
    ix = x + 18
    inner = w - 36
    parts = [
        f'<g class="tile" style="animation-delay: {(idx + 1) * 120}ms;">',
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{TILE_H}" rx="10" fill="{PALETTE["bg_deep"]}" stroke="{PALETTE["border"]}"/>',
        f'<rect x="{ix:.1f}" y="{y}" width="40" height="3" rx="1.5" fill="{accent}"/>',
        f'<text x="{ix:.1f}" y="{y + 32}" font-family="{FONT}" font-size="16" font-weight="700" fill="{accent}">{esc(p.name)}</text>',
        f'<text x="{ix:.1f}" y="{y + 50}" font-family="{MONO}" font-size="9.5" letter-spacing="0.6" fill="{PALETTE["muted"]}">{esc(p.tagline)}</text>',
    ]
    for i, line in enumerate(wrap(p.summary, DESC_SIZE, inner, MAX_DESC_LINES)):
        parts.append(
            f'<text x="{ix:.1f}" y="{y + 74 + i * DESC_LINE:.1f}" font-family="{FONT}" font-size="{DESC_SIZE}" fill="{PALETTE["text"]}">{esc(line)}</text>'
        )
    chips_svg, _ = render_tech_chips(list(p.chips), int(ix), int(y + TILE_H - 30))
    parts.append(chips_svg)
    parts.append("</g>")
    return "\n".join(parts)


def _footer(y: float) -> str:
    chips_w = sum(text_width(n, 11) + 20 + 12 + 2 + 6 + 6 for n, _, _ in FOOTER_CHIPS)
    chips_svg, _ = render_tech_chips(list(FOOTER_CHIPS), int(WIDTH - PAD - chips_w + 6), int(y - 13))
    return "\n".join([
        f'<g class="tile" style="animation-delay: 520ms;">',
        f'<text x="{PAD}" y="{y}" font-family="{FONT}" font-size="12.5" fill="{PALETTE["muted"]}">'
        f'<tspan fill="{PALETTE["green"]}" font-family="{MONO}" font-weight="700">$ </tspan>{esc(FOOTER)}</text>',
        chips_svg,
        "</g>",
    ])


def generate_experience_svg() -> str:
    tile_w = (WIDTH - 2 * PAD - 2 * GAP) / 3
    tiles_y = PAD + ROLE_H + 16
    footer_y = tiles_y + TILE_H + 32
    height = footer_y + PAD - 2

    css = """
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.55; } }
@keyframes ring { 0% { opacity: 0.7; } 70%, 100% { opacity: 0; } }
.tile { animation: fadeIn 0.6s ease-out backwards; }
.pulse { animation: pulse 2s ease-in-out infinite; }
.ring { animation: ring 2s ease-out infinite; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""
    parts = [card_frame(WIDTH, height), styles(css), _role_row()]
    for i, product in enumerate(PRODUCTS):
        parts.append(_product_tile(product, PAD + i * (tile_w + GAP), tiles_y, tile_w, i))
    parts.append(_footer(footer_y))
    parts.append("</svg>")
    return "\n".join(parts)


def render(data: dict, out_path: str) -> None:
    """Orchestrator interface (static content)."""
    svg = generate_experience_svg()
    xml.dom.minidom.parseString(svg)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(svg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the experience SVG card")
    parser.add_argument("--mock", action="store_true", help="Accepted for CLI parity; card is static")
    parser.add_argument("--out", type=str, default="profile/experience.svg")
    args = parser.parse_args()
    render({}, args.out)
    print(f"✓ Experience SVG written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
