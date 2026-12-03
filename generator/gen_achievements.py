#!/usr/bin/env python3
"""
Achievements card: the hackathon record plus research recognition.

Layout (920 wide, no in-card title — the README section banner carries it):
  row 1  four hackathon tiles: date, rank, field size, event, project,
         and a "top x%" chip derived from rank / field (rounded UP, so it
         never overstates the result)
  row 2  two wide tiles: the accepted paper and the Avishkar finals

Every fact mirrors the resume and omkar-kadam.vercel.app; keep them in step.
Animations are opacity-only (transform keyframes would clobber positioning).
"""

import argparse
import math
import os
import sys
import xml.dom.minidom
from dataclasses import dataclass
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).parent))

from theme import FONT, MONO, PALETTE, card_frame, esc, styles, text_width

WIDTH = 920
PAD = 22
GAP = 14
TILE_H = 160
WIDE_H = 84


@dataclass(frozen=True)
class Result:
    date: str          # "APR 2026"
    city: str          # "BENGALURU"
    rank_label: str    # "7th", "Top 10"
    rank: int          # worst rank the label allows, for the percentile
    field: int         # number of teams
    field_label: str   # "of 31,000+ teams"
    event: str
    project: str
    accent: str        # PALETTE key


@dataclass(frozen=True)
class Recognition:
    title: str
    line1: str
    line2: str
    glyph: str         # 24x24 path, drawn with evenodd
    accent: str


RESULTS = (
    Result("APR 2026", "BENGALURU", "7th", 7, 31000, "of 31,000+ teams", "Meta PyTorch Hackathon", "Chakravyuh", "orange"),
    Result("AUG 2026", "HYDERABAD", "Top 10", 10, 15000, "of 15,000+ teams", "ET AI Hackathon 2.0", "VayuNetra", "blue"),
    Result("OCT 2026", "MUMBAI", "Top 10", 10, 7500, "of 7,500 teams", "Paytm AI Hackathon", "Chhatri", "purple"),
    Result("SEP 2026", "PUNE", "Top 7", 7, 7000, "of 7,000+ teams", "iQOO Hackathon 2026", "Fitmon", "teal"),
)

DOC = (
    "M6 2h8l6 6v12a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm7 1.5V9h5.5L13 3.5z"
    "M8 13h8v1.6H8zm0 3.5h8v1.6H8z"
)
MEDAL = (
    "M7 1h4l1.6 4.2h-4zM13 1h4l-2.6 5.2h-1.2zM12 7a7.5 7.5 0 1 1 0 15 7.5 7.5 0 0 1 0-15z"
    "m0 3.2 1.5 3.1 3.4.5-2.45 2.4.58 3.4L12 18l-3.03 1.6.58-3.4L7.1 13.8l3.4-.5z"
)

RECOGNITION = (
    Recognition(
        "Paper accepted · Springer Nature",
        "Discover Internet of Things · co-author · in press, 2026",
        "V2V blind-spot detection with collision-risk indexing",
        DOC,
        "cyan",
    ),
    Recognition(
        "Finalist · Avishkar 2025",
        "Mumbai University's research project competition",
        "Reached the finals with the V2V collision-risk research",
        MEDAL,
        "green",
    ),
)


def top_percent(rank: int, field: int) -> str:
    """rank/field as a percentage, rounded UP to 2 decimals: 7/31000 -> '0.03'."""
    pct = math.ceil(rank / field * 100 * 100) / 100
    return f"{pct:.2f}".rstrip("0").rstrip(".")


def _fit(text: str, size: float, max_w: float) -> str:
    """Trim with an ellipsis until text fits max_w."""
    if text_width(text, size) <= max_w:
        return text
    while text and text_width(text + "…", size) > max_w:
        text = text[:-1]
    return text.rstrip(" ,·—") + "…"


def _tile(r: Result, x: float, y: float, w: float, idx: int) -> str:
    accent = PALETTE[r.accent]
    ix = x + 18
    chip = f"TOP {top_percent(r.rank, r.field)}%"
    chip_w = text_width(chip, 10) + len(chip) * 0.8 + 14
    parts = [
        f'<g class="tile" style="animation-delay: {idx * 110}ms;">',
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{TILE_H}" rx="10" fill="{PALETTE["bg_deep"]}" stroke="{PALETTE["border"]}"/>',
        f'<rect x="{ix:.1f}" y="{y}" width="40" height="3" rx="1.5" fill="{accent}"/>',
        f'<text x="{ix:.1f}" y="{y + 31}" font-family="{MONO}" font-size="10.5" letter-spacing="0.8" fill="{PALETTE["muted"]}">{esc(r.date)}</text>',
        f'<text x="{ix:.1f}" y="{y + 72}" font-family="{FONT}" font-size="36" font-weight="800" fill="{accent}">{esc(r.rank_label)}</text>',
        f'<text x="{ix:.1f}" y="{y + 93}" font-family="{FONT}" font-size="13" fill="{PALETTE["text"]}">{esc(r.field_label)}</text>',
        f'<line x1="{ix:.1f}" y1="{y + 108}" x2="{x + w - 18:.1f}" y2="{y + 108}" stroke="{PALETTE["border"]}"/>',
        f'<text x="{ix:.1f}" y="{y + 128}" font-family="{FONT}" font-size="13" font-weight="600" fill="{PALETTE["text"]}">{esc(_fit(r.event, 13, w - 36))}</text>',
        f'<text x="{ix:.1f}" y="{y + 147}" font-family="{FONT}" font-size="12" fill="{PALETTE["muted"]}">with '
        f'<tspan font-weight="700" fill="{accent}">{esc(r.project)}</tspan></text>',
        f'<text x="{x + w - 18:.1f}" y="{y + 147}" text-anchor="end" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{PALETTE["muted"]}">{esc(r.city)}</text>',
        # derived percentile chip, top-right, level with the date
        f'<rect x="{x + w - 16 - chip_w:.1f}" y="{y + 17}" width="{chip_w:.1f}" height="20" rx="10" fill="{accent}" fill-opacity="0.13" stroke="{accent}" stroke-opacity="0.45"/>',
        f'<text x="{x + w - 16 - chip_w / 2:.1f}" y="{y + 30.5}" text-anchor="middle" font-family="{FONT}" font-size="10" font-weight="700" letter-spacing="0.8" fill="{accent}">{esc(chip)}</text>',
    ]
    if idx == 0:
        # The headline result gets a slow breathing outline
        parts.append(
            f'<rect class="glow" x="{x:.1f}" y="{y}" width="{w:.1f}" height="{TILE_H}" rx="10" fill="none" stroke="{accent}" stroke-width="1.5"/>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def _wide_tile(rec: Recognition, x: float, y: float, w: float, idx: int) -> str:
    accent = PALETTE[rec.accent]
    gx, gy = x + 18, y + (WIDE_H - 40) / 2
    tx = gx + 40 + 14
    text_max = w - (tx - x) - 18
    return "\n".join([
        f'<g class="tile" style="animation-delay: {(4 + idx) * 110}ms;">',
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{WIDE_H}" rx="10" fill="{PALETTE["bg_deep"]}" stroke="{PALETTE["border"]}"/>',
        f'<rect x="{gx:.1f}" y="{gy:.1f}" width="40" height="40" rx="10" fill="{accent}" fill-opacity="0.13" stroke="{accent}" stroke-opacity="0.4"/>',
        f'<g transform="translate({gx + 9:.1f},{gy + 9:.1f}) scale(0.9167)"><path d="{rec.glyph}" fill="{accent}" fill-rule="evenodd"/></g>',
        f'<text x="{tx:.1f}" y="{y + 29}" font-family="{FONT}" font-size="14" font-weight="700" fill="{accent}">{esc(_fit(rec.title, 14, text_max))}</text>',
        f'<text x="{tx:.1f}" y="{y + 49}" font-family="{FONT}" font-size="12" fill="{PALETTE["text"]}">{esc(_fit(rec.line1, 12, text_max))}</text>',
        f'<text x="{tx:.1f}" y="{y + 66}" font-family="{FONT}" font-size="12" fill="{PALETTE["muted"]}">{esc(_fit(rec.line2, 12, text_max))}</text>',
        "</g>",
    ])


def generate_achievements_svg() -> str:
    tile_w = (WIDTH - 2 * PAD - 3 * GAP) / 4
    wide_w = (WIDTH - 2 * PAD - GAP) / 2
    row2_y = PAD + TILE_H + GAP
    height = row2_y + WIDE_H + PAD

    css = """
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes breathe { 0%, 100% { opacity: 0.15; } 50% { opacity: 0.75; } }
.tile { animation: fadeIn 0.6s ease-out backwards; }
.glow { animation: breathe 3.2s ease-in-out infinite; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""
    parts: List[str] = [card_frame(WIDTH, height), styles(css)]
    for i, r in enumerate(RESULTS):
        parts.append(_tile(r, PAD + i * (tile_w + GAP), PAD, tile_w, i))
    for i, rec in enumerate(RECOGNITION):
        parts.append(_wide_tile(rec, PAD + i * (wide_w + GAP), row2_y, wide_w, i))
    parts.append("</svg>")
    return "\n".join(parts)


def render(data: dict, out_path: str) -> None:
    """Orchestrator interface (static content)."""
    svg = generate_achievements_svg()
    xml.dom.minidom.parseString(svg)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(svg)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the achievements SVG card")
    parser.add_argument("--mock", action="store_true", help="Accepted for CLI parity; card is static")
    parser.add_argument("--out", type=str, default="profile/achievements.svg")
    args = parser.parse_args()
    render({}, args.out)
    print(f"✓ Achievements SVG written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
