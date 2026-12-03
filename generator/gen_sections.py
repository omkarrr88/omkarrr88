#!/usr/bin/env python3
"""
Section banners SVG generator for GitHub profile.
Creates 7 section header banners with consistent slim design.

Contract:
  Generates 7 banner SVGs (920x56 each):
  - section-about.svg, section-achievements.svg, section-experience.svg
  - section-projects.svg, section-tech.svg, section-stats.svg, section-snake.svg
  Each banner: glyph chip (accent color, rounded) + title + gradient rule
  Transparent background (floats on GitHub's own background)
  --mock: Use static mock data (default True)
  --out PATH: Output directory (files named section-{name}.svg)
"""

import argparse
import os
import xml.dom.minidom
from theme import PALETTE, FONT, esc, styles, text_width as theme_text_width


# Glyph paths (24x24 SVG paths, centered in 0-24 viewBox)
GLYPHS = {
    # Person silhouette — solid shapes only; the previous info-disc glyph
    # relied on evenodd cutouts and rendered as a solid ball
    "about": "M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z",
    # Trophy; inner handle holes need evenodd (see EVENODD)
    "achievements": "M7 3h10v2h3v3a4.5 4.5 0 0 1-4.1 4.48A5.5 5.5 0 0 1 13 15.9V19h3.5v2h-9v-2H11v-3.1a5.5 5.5 0 0 1-2.9-3.42A4.5 4.5 0 0 1 4 8V5h3zm0 4H6v1a2.5 2.5 0 0 0 1.27 2.18A5.6 5.6 0 0 1 7 8.5zm10 0v1.5c0 .57-.09 1.13-.27 1.68A2.5 2.5 0 0 0 18 8V7z",
    # Briefcase; the clasp gap needs evenodd
    "experience": "M9 3h6a2 2 0 0 1 2 2v1h3a2 2 0 0 1 2 2v4.5H2V8a2 2 0 0 1 2-2h3V5a2 2 0 0 1 2-2zm0 2v1h6V5zM2 14h8v1.5h4V14h8v5a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2z",
    "tech": "M19.43 12.98c.04-.32.07-.64.07-.98 0-.34-.03-.66-.07-.98l2.11-1.65c.19-.15.24-.42.12-.64l-2-3.46c-.12-.22-.37-.29-.59-.22l-2.49 1c-.52-.4-1.08-.73-1.69-.98l-.37-2.65c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.37 2.65c-.61.25-1.17.59-1.69.98l-2.49-1c-.22-.09-.47 0-.59.22l-2 3.46c-.13.22-.07.49.12.64l2.11 1.65c-.04.32-.07.65-.07.98s.03.66.07.98l-2.11 1.65c-.19.15-.24.42-.12.64l2 3.46c.12.22.37.29.59.22l2.49-1c.52.4 1.08.73 1.69.98l.37 2.65c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.37-2.65c.61-.25 1.17-.59 1.69-.98l2.49 1c.23.09.48 0 .59-.22l2-3.46c.12-.22.07-.49-.12-.64l-2.11-1.65zM12 15.5c-1.93 0-3.5-1.57-3.5-3.5s1.57-3.5 3.5-3.5 3.5 1.57 3.5 3.5-1.57 3.5-3.5 3.5z",  # Wrench/gear icon
    "projects": "M12 2 2 7l10 5 10-5zM3.8 11.1 2 12l10 5 10-5-1.8-.9L12 15.2zm0 5L2 17l10 5 10-5-1.8-.9L12 20.2z",  # Layers
    "stats": "M5 9.1h3V19H5zM10.1 5h2.8v14h-2.8zm5.9 5H19v9h-3.1z",  # Bar chart icon
    "snake": "M3 12c1-1 2-1 3-2s1-2 2-3 2-1 3-2 2-1 3 0 1 2 0 3-2 1-3 2-1 2-2 3-2 1-3 2-2 1-3 0-1-2 0-3 2-1 3-2 1-2 2-3 1-2 2-3 2-1 3-2",  # Winding path (simplified)
}

# Glyphs whose cut-outs depend on the even-odd fill rule
EVENODD = {"achievements", "experience"}

# Accent colors for each section (from PALETTE keys)
SECTION_ACCENTS = {
    "about": "blue",
    "achievements": "orange",
    "experience": "cyan",
    "tech": "purple",
    "projects": "red",
    "stats": "teal",
    "snake": "green",
}

# Display titles
SECTION_TITLES = {
    "about": "About Me",
    "achievements": "Achievements",
    "experience": "Experience",
    "tech": "Tech Stack",
    "projects": "Featured Projects",
    "stats": "GitHub Stats",
    "snake": "Contribution Snake",
}


def generate_section_banner(
    section_key: str,
    title: str,
    glyph_d: str,
    accent_key: str,
    out_path: str,
) -> None:
    """
    Generate a single section banner SVG.

    Args:
        section_key: Section key (e.g., "about")
        title: Display title (e.g., "About")
        glyph_d: SVG path d attribute (24x24)
        accent_key: Key in PALETTE for accent color
        out_path: Output file path
    """
    width, height = 920, 56
    chip_size = 32  # Glyph chip outer size
    chip_x = 8  # Left padding
    chip_y = (height - chip_size) / 2  # Vertically centered

    # Title text positioned next to chip
    title_x = chip_x + chip_size + 16  # chip + gap
    title_y = height / 2 + 7  # Vertically centered (rough baseline adjustment)

    # Gradient rule starts after title text + gap
    title_width = theme_text_width(title, 20)
    gradient_start_x = title_x + title_width + 20  # title + gap

    # Get accent color from PALETTE
    accent_color = PALETTE[accent_key]

    # Create SVG with transparent background
    svg_content = f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">\n'

    # CSS animations (opacity-only, no transform keyframes)
    css = """
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
g {
  animation: fadeIn 0.5s ease-out forwards;
}
"""
    svg_content += styles(css) + "\n"

    # Wrapping content group
    svg_content += '<g>\n'

    # Glyph chip (rounded rect background)
    chip_rx = chip_size / 2  # Fully rounded
    svg_content += f'<rect x="{chip_x}" y="{chip_y}" width="{chip_size}" height="{chip_size}" rx="{chip_rx}" fill="{accent_color}" opacity="0.15"/>\n'

    # Glyph icon (24x24, centered in chip)
    fill_rule = ' fill-rule="evenodd"' if section_key in EVENODD else ""
    glyph_x = chip_x + (chip_size - 24) / 2
    glyph_y = chip_y + (chip_size - 24) / 2
    svg_content += f'<g transform="translate({glyph_x},{glyph_y})"><path d="{glyph_d}" fill="{accent_color}"{fill_rule}/></g>\n'

    # Section title (20px, 700 weight)
    svg_content += f'<text x="{title_x}" y="{title_y}" font-family="{FONT}" font-size="20" font-weight="700" fill="{PALETTE["text"]}">{esc(title)}</text>\n'

    # Gradient rule (accent -> transparent)
    # SVG linearGradient to fade from accent to transparent
    gradient_id = f"rule-gradient-{section_key}"
    svg_content += f'''<defs>
<linearGradient id="{gradient_id}" x1="0%" y1="0%" x2="100%" y2="0%">
<stop offset="0%" style="stop-color:{accent_color};stop-opacity:1" />
<stop offset="100%" style="stop-color:{accent_color};stop-opacity:0" />
</linearGradient>
</defs>
'''

    # Thin horizontal line (1px) vertically centered
    rule_y = height / 2 - 0.5
    rule_height = 1
    rule_width = width - gradient_start_x - 20
    svg_content += f'<rect x="{gradient_start_x}" y="{rule_y}" width="{rule_width}" height="{rule_height}" fill="url(#{gradient_id})"/>\n'

    # Slow light sweep along the rule (SMIL x animation — attribute-based)
    sweep_end = gradient_start_x + rule_width - 60
    svg_content += (
        f'<rect x="{gradient_start_x}" y="{rule_y - 0.5}" width="60" height="2" rx="1" '
        f'fill="{accent_color}" opacity="0.45">\n'
        f'  <animate attributeName="x" from="{gradient_start_x}" to="{sweep_end}" '
        f'dur="4.5s" repeatCount="indefinite"/>\n'
        f'  <animate attributeName="opacity" values="0;0.45;0.45;0" keyTimes="0;0.15;0.75;1" '
        f'dur="4.5s" repeatCount="indefinite"/>\n'
        f'</rect>\n'
    )

    svg_content += '</g>\n'
    svg_content += '</svg>'

    # Validate XML
    try:
        xml.dom.minidom.parseString(svg_content)
    except Exception as e:
        print(f"✗ XML validation failed for {section_key}: {e}")
        raise

    # Ensure output directory exists
    os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else ".", exist_ok=True)

    # Write SVG
    with open(out_path, "w") as f:
        f.write(svg_content)

    print(f"✓ Section banner generated: {out_path}")


def render_all(data: dict, base_out_dir: str = "profile") -> None:
    """
    Render all section banners (orchestrator interface).

    Args:
        data: Shared data dict (unused for section banners, always static)
        base_out_dir: Base output directory for all banner files
    """
    generate_all_banners(base_out_dir, mock=False)


def generate_all_banners(base_out_dir: str = "profile", mock: bool = True) -> None:
    """Generate every section banner, in README order."""

    sections = [
        (key, SECTION_TITLES[key], GLYPHS[key], SECTION_ACCENTS[key])
        for key in ("about", "achievements", "experience", "projects", "tech", "stats", "snake")
    ]

    for section_key, title, glyph_d, accent_key in sections:
        out_path = os.path.join(base_out_dir, f"section-{section_key}.svg")
        generate_section_banner(section_key, title, glyph_d, accent_key, out_path)


def main():
    parser = argparse.ArgumentParser(description="Generate section banner SVGs for GitHub profile")
    parser.add_argument("--mock", action="store_true", default=True, help="Use mock data (always True)")
    parser.add_argument(
        "--out",
        type=str,
        default="profile",
        help="Output directory (files named section-{name}.svg)",
    )

    args = parser.parse_args()

    try:
        generate_all_banners(args.out, args.mock)
        print(f"✓ Successfully created all section banners in {args.out}")
    except Exception as e:
        print(f"✗ Error: {e}")
        exit(1)


if __name__ == "__main__":
    main()
