#!/usr/bin/env python3
"""
Projects SVG generator for GitHub profile.
Creates individual project cards with consistent design.

Contract:
  Generates 6 project cards (452x150 each):
  - chakravyuh, vayunetra, chhatri, fitmon, run-debugger, v2v
  Each card: accent bar + category eyebrow + name + placement pill
  + description (wrapped, 3 lines) + tech chips
  Facts mirror the resume and omkar-kadam.vercel.app; keep them in step.
  --mock: Use static mock data (default True)
  --out PATH: Output SVG file path (pattern: profile/project-{name}.svg)
"""

import argparse
import os
import xml.dom.minidom
from dataclasses import dataclass
from typing import List, Optional, Tuple
from theme import PALETTE, FONT, MONO, esc, card_frame, styles, text_width as theme_text_width, get_brand_hex
from icons import ICONS


def wrap_text(text: str, max_px: float = 410, font_size: float = 12.5, max_lines: int = 3) -> List[str]:
    """Greedy word wrap by estimated pixel width; ellipsis past max_lines."""
    lines: List[str] = []
    current = ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if theme_text_width(trial, font_size) <= max_px:
            current = trial
        else:
            if current:  # a single over-wide first word must not leave an empty line
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:  # truncate with ellipsis rather than cutting silently
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;") + "…"
    return lines


def render_tech_chips(
    chips: List[Tuple[str, str, str]],  # (name, icon_key, is_text_chip)
    x: int,
    y: int,
    max_chips: int = 3,
) -> Tuple[str, int]:
    """
    Render mini tech chips (up to 3).
    Returns (svg_string, max_x_used).
    """
    svg = ""
    current_x = x
    chip_height = 18
    padding = 6

    for i, (name, icon_key, is_text) in enumerate(chips[:max_chips]):
        if is_text:
            # Text-only chip (no icon)
            text_width = theme_text_width(name, 11) + padding * 2
            svg += f'<rect x="{current_x}" y="{y}" width="{text_width}" height="{chip_height}" rx="9" fill="{PALETTE["bg_deep"]}" stroke="{PALETTE["border"]}" stroke-width="0.5"/>'
            text_x = current_x + padding
            text_y = y + 13
            svg += f'<text x="{text_x}" y="{text_y}" font-family="{FONT}" font-size="11" fill="{PALETTE["text"]}">{esc(name)}</text>'
            current_x += text_width + 6  # 6px gap
        else:
            # Icon + text chip
            icon = ICONS.get(icon_key, {})
            icon_d = icon.get("d", "")
            # Dark theme: prefer the icon's display colour (near-black brand
            # marks like Railway vanish on dark chips); light uses brand hex.
            is_dark = PALETTE["bg"] != "#ffffff"
            icon_hex = (icon.get("display_hex") if is_dark else None) or icon.get("hex", "999999")

            text_width = theme_text_width(name, 11) + 20  # icon (12px) + gap (2px) + text + padding
            chip_width = 12 + 2 + text_width + padding

            svg += f'<rect x="{current_x}" y="{y}" width="{chip_width}" height="{chip_height}" rx="9" fill="{PALETTE["bg_deep"]}" stroke="{PALETTE["border"]}" stroke-width="0.5"/>'

            # Icon (12x12)
            if icon_d:
                icon_x = current_x + padding
                icon_y = y + 3
                adjusted_hex = get_brand_hex(icon_hex)
                svg += f'<g transform="translate({icon_x},{icon_y}) scale(0.5)"><path d="{icon_d}" fill="#{adjusted_hex}"/></g>'

            # Text
            text_x = current_x + 12 + 2 + padding
            text_y = y + 13
            svg += f'<text x="{text_x}" y="{text_y}" font-family="{FONT}" font-size="11" fill="{PALETTE["text"]}">{esc(name)}</text>'

            current_x += chip_width + 6  # 6px gap

    return svg, current_x


@dataclass(frozen=True)
class Project:
    key: str
    title: str
    category: str                      # eyebrow, e.g. "ML · REINFORCEMENT LEARNING"
    placement: Optional[str]           # pill text, e.g. "7th of 31,000+"
    description: str
    chips: Tuple[Tuple[str, str, bool], ...]
    accent: str                        # hex without '#'


PROJECTS: Tuple[Project, ...] = (
    Project(
        "chakravyuh", "Chakravyuh", "ML · MULTI-AGENT RL", "7th of 31,000+",
        "Five-agent RL environment for UPI fraud. A Qwen2.5-7B analyzer fine-tuned with LoRA "
        "and GRPO catches 99.3% of scams at 6.7% false positives, tied with Llama-3.3-70B.",
        (("PyTorch", "pytorch", False), ("Hugging Face", "huggingface", False), ("FastAPI", "fastapi", False)),
        "ff9e64",
    ),
    Project(
        "vayunetra", "VayuNetra", "AI AGENTS · GEOSPATIAL ML", "Top 10 of 15,000+",
        "Air-quality intelligence for 10 Indian cities: attributes PM2.5 to its sources for "
        "every km², forecasts 72 hours ahead, and sends advisories in 8 languages.",
        (("LangGraph", "langgraph", False), ("FastAPI", "fastapi", False), ("React", "react", False)),
        "7aa2f7",
    ),
    Project(
        "chhatri", "Chhatri", "AI AGENTS · FINTECH", "Top 10 of 7,500",
        "Income cover for Paytm merchants where the claim starts itself: a storm that drops "
        "a ward's sales pays every insured shop the same day, no claim form.",
        (("FastAPI", "fastapi", False), ("Gemini", "googlegemini", False), ("React", "react", False)),
        "bb9af7",
    ),
    Project(
        "fitmon", "Fitmon", "ANDROID · ON-DEVICE ML", "Top 7 of 7,000+",
        "An Android fitness game where the camera referees every rep: on-device pose tracking "
        "grades depth, range, tempo and alignment; a Gemma 3n coach speaks from data.",
        (("Kotlin", "kotlin", False), ("Compose", "jetpackcompose", False), ("MediaPipe", "mediapipe", False)),
        "73daca",
    ),
    Project(
        "run-debugger", "PyTorch Run Debugger", "ML · RL ENVIRONMENT", "Meta PyTorch · round 1",
        "AI agents diagnose 7 real broken training runs (exploding gradients, data leakage, "
        "BatchNorm in eval mode), rewarded for what they inspect first.",
        (("PyTorch", "pytorch", False), ("FastAPI", "fastapi", False), ("Docker", "docker", False)),
        "f7768e",
    ),
    Project(
        "v2v", "V2V Blind Spot Detection", "RESEARCH · VEHICLE SAFETY", "Springer paper",
        "A collision-risk index from five fields every vehicle already broadcasts: AUC 0.987 "
        "on 146,051 vehicle pairs in SUMO. Avishkar 2025 finalist.",
        (("Python", "python", False), ("XGBoost", "", True), ("SUMO", "", True)),
        "7dcfff",
    ),
)

TROPHY = "M6 2h12v2h3v3a5 5 0 0 1-4.6 5A6 6 0 0 1 13 14.9V18h4v4H7v-4h4v-3.1A6 6 0 0 1 7.6 12 5 5 0 0 1 3 7V4h3zm0 4H5v1a3 3 0 0 0 1.2 2.4A6 6 0 0 1 6 8zm12 0v2a6 6 0 0 1-.2 1.4A3 3 0 0 0 19 7V6z"


def _placement_pill(text: str, accent: str, right: float, y: float) -> str:
    w = theme_text_width(text, 10.5) + 34
    x = right - w
    return (
        f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="#{accent}" fill-opacity="0.13" stroke="#{accent}" stroke-opacity="0.5"/>'
        f'<g transform="translate({x + 9:.1f},{y + 5}) scale(0.5)"><path d="{TROPHY}" fill="#{accent}" fill-rule="evenodd"/></g>'
        f'<text x="{x + 25:.1f}" y="{y + 15}" font-family="{FONT}" font-size="10.5" font-weight="700" fill="#{accent}">{esc(text)}</text>'
    )


def generate_project_card(project: Project, out_path: str, star_count: Optional[int] = None) -> None:
    """Render one 452x150 project card to out_path."""
    width, height = 452, 150
    accent = project.accent
    if PALETTE["bg"] == "#ffffff":
        # Light theme: map the dark-theme accent onto its light twin for contrast
        accent = LIGHT_ACCENTS.get(accent, accent)

    # Opacity-only: transform keyframes would override the transform
    # attributes that position the mini chip icons (collapsing them to 0,0).
    css = """
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.body { animation: fadeIn 0.6s ease-out backwards; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
"""
    parts = [card_frame(width, height), styles(css)]
    parts.append(f'<rect x="0.5" y="0.5" width="4" height="{height - 1}" fill="#{accent}" rx="10" ry="0"/>')
    parts.append('<g class="body">')
    parts.append(
        f'<text x="22" y="27" font-family="{MONO}" font-size="9.5" letter-spacing="0.8" fill="{PALETTE["muted"]}">{esc(project.category)}</text>'
    )
    parts.append(
        f'<text x="22" y="50" font-family="{FONT}" font-size="17" font-weight="700" fill="#{accent}">{esc(project.title)}</text>'
    )
    if project.placement:
        parts.append(_placement_pill(project.placement, accent, width - 16, 14))

    # Star count beside the title once the repo has real traction (>= 2)
    if star_count is not None and star_count >= 2:
        sx = 22 + theme_text_width(project.title, 17) + 10
        parts.append(
            f'<text x="{sx:.1f}" y="49" font-family="{FONT}" font-size="12" font-weight="600" fill="{PALETTE["orange"]}">★ {star_count}</text>'
        )

    for i, line in enumerate(wrap_text(project.description, max_px=width - 40)):
        parts.append(
            f'<text x="22" y="{72 + i * 16.5:.1f}" font-family="{FONT}" font-size="12.5" fill="{PALETTE["text"]}">{esc(line)}</text>'
        )

    chips_svg, _ = render_tech_chips(list(project.chips), 22, height - 30)
    parts.append(chips_svg)
    parts.append("</g>")
    parts.append("</svg>")
    svg_content = "\n".join(parts)

    xml.dom.minidom.parseString(svg_content)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w") as f:
        f.write(svg_content)
    print(f"✓ Project card generated: {out_path}")


# Dark-theme accent -> light-theme equivalent (mirrors theme.PALETTE_LIGHT)
LIGHT_ACCENTS = {
    "7aa2f7": "3d59a1",
    "bb9af7": "7847bd",
    "73daca": "0f766e",
    "9ece6a": "587539",
    "ff9e64": "b15c00",
    "f7768e": "c64343",
    "7dcfff": "0369a1",
}


def render_all(data: dict, base_out_dir: str = "profile") -> None:
    """Render all project cards (orchestrator interface)."""
    generate_all_projects(base_out_dir, data=data)


def generate_all_projects(base_out_dir: str = "profile", mock: bool = True, data: Optional[dict] = None) -> None:
    """Generate all project cards; star counts come from data['project_stars']."""
    project_stars = (data or {}).get("project_stars", {})
    for project in PROJECTS:
        out_path = os.path.join(base_out_dir, f"project-{project.key}.svg")
        generate_project_card(project, out_path, project_stars.get(project.key))


def main():
    parser = argparse.ArgumentParser(description="Generate project card SVGs for GitHub profile")
    parser.add_argument("--mock", action="store_true", default=True, help="Use mock data (always True)")
    parser.add_argument(
        "--out",
        type=str,
        default="profile",
        help="Output directory (files named project-{name}.svg)",
    )

    args = parser.parse_args()

    try:
        generate_all_projects(args.out, args.mock)
        print(f"✓ Successfully created all project cards in {args.out}")
    except Exception as e:
        print(f"✗ Error: {e}")
        exit(1)


if __name__ == "__main__":
    main()
