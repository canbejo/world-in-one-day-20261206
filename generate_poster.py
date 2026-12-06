#!/usr/bin/env python3
"""Deterministic editorial broadsheet poster generator (1024x1024 PNG).

Builds a newspaper front-page summary ("THE WORLD IN ONE DAY") from structured
news data using Pillow and locally installed system fonts, with original
procedural cartography and category iconography.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

# Logical canvas dimensions (rendered at 2x and downsampled for crisp anti-aliasing)
LOGICAL_SIZE = 1024
SCALE = 2
CANVAS_SIZE = LOGICAL_SIZE * SCALE

# Editorial broadsheet palette (high contrast, warm newsprint, restrained accents)
PALETTE = {
    "paper": (246, 240, 227),          # Warm cream newsprint
    "paper_alt": (237, 230, 213),      # Tinted editorial card background
    "paper_band": (233, 224, 204),     # Bottom strip subtle tint
    "paper_deep": (223, 213, 190),     # Subtle badge/callout tint
    "ink": (23, 22, 19),               # Near-black editorial ink
    "ink_soft": (58, 53, 46),          # Body copy ink
    "ink_muted": (104, 96, 84),        # Metadata & secondary labels
    "rule": (196, 186, 165),           # Hairline column/item rules
    "rule_strong": (38, 35, 30),       # Heavy broadsheet rules
    "red": (166, 52, 41),              # Brick red (conflict / lead)
    "red_light": (244, 223, 219),      # Soft brick tint
    "teal": (27, 99, 104),             # Deep teal (asia / tech / science / justice)
    "teal_light": (219, 234, 233),     # Soft ocean / teal tint
    "mustard": (176, 121, 24),         # Warm ochre mustard (elections / africa / economy)
    "mustard_light": (244, 234, 206),  # Soft mustard tint
    "slate": (46, 72, 92),             # Editorial slate blue-teal (americas)
    "ocean": (214, 226, 224),          # Globe ocean parchment-teal
    "ocean_edge": (187, 206, 205),     # Globe limb shade
    "land": (205, 194, 166),           # Globe stylized land fill
    "land_stroke": (64, 92, 92),       # Globe coastline outline
    "white": (252, 249, 242),          # Crisp cream-white text on dark bars
}

# Verified dataset for Sunday, 6 December 2026
DEFAULT_EDITION: dict[str, Any] = {
    "masthead": "THE WORLD IN ONE DAY",
    "date_label": "SUNDAY · 6 DECEMBER 2026",
    "subtitle": "War, elections, climate shocks — and a planet still moving",
    "edition_left": "GLOBAL BROADSHEET · DAILY EDITION",
    "edition_right": "22 DISPATCHES · 6 CONTINENTS",
    "footer_sources": (
        "Reported 6 Dec 2026 · Sources: Reuters, AP, Al Jazeera, NYT, "
        "Horizon, public reports"
    ),
    "footer_note": "Claims attributed where unconfirmed",
    "globe": {
        "center_lat": 24.0,
        "center_lon": 38.0,
        "caption": "24-HOUR FLASHPOINTS",
        "hotspots": [
            {"label": "Gaza", "lat": 31.5, "lon": 34.5, "color": "red", "primary": True},
            {"label": "Kyiv", "lat": 50.4, "lon": 30.5, "color": "red", "primary": False},
            {"label": "Reko Diq", "lat": 29.1, "lon": 62.0, "color": "red", "primary": False},
            {"label": "Hormuz", "lat": 26.6, "lon": 56.3, "color": "red", "primary": False},
            {"label": "Fujian", "lat": 26.1, "lon": 119.3, "color": "teal", "primary": False},
            {"label": "Java", "lat": -7.5, "lon": 112.7, "color": "teal", "primary": False},
            {"label": "Gambia", "lat": 13.5, "lon": -16.6, "color": "mustard", "primary": False},
            {"label": "Channel", "lat": 50.8, "lon": 1.3, "color": "teal", "primary": False},
        ],
    },
    "lead": {
        "region": "GAZA",
        "category": "conflict",
        "badge": "LEAD · GAZA",
        "status_tag": "UNCONFIRMED BY HAMAS",
        "headline": "Israel says strike killed Hamas military chief Nafez Sabih",
        "deck": (
            "Israeli officials say the top commander died in an overnight strike on "
            "Gaza City. Hamas had not confirmed the reported killing."
        ),
        "dateline": "MIDDLE EAST FLASHPOINT · CLAIM ATTRIBUTED TO ISRAEL",
    },
    "major_right": [
        {
            "region": "PAKISTAN",
            "category": "conflict",
            "accent": "red",
            "headline": "Eight hostages killed in Reko Diq mine attack",
            "summary": (
                "Militants struck the Reko Diq copper-gold mine in Balochistan, "
                "killing eight hostages."
            ),
        },
        {
            "region": "UKRAINE",
            "category": "conflict",
            "accent": "red",
            "headline": "At least 12 killed in Russian missile strikes",
            "summary": (
                "Russian attacks targeted Kyiv and the Kaniv hydroelectric dam, "
                "leaving at least 12 dead."
            ),
        },
    ],
    "major_mid": [
        {
            "region": "UNITED STATES",
            "category": "justice",
            "accent": "teal",
            "tag": "MILITARY JUSTICE",
            "headline": "Military executes Fort Hood attacker Nidal Hasan",
            "summary": (
                "Executed by firing squad — the first US military execution since 1961."
            ),
        },
        {
            "region": "STRAIT OF HORMUZ",
            "category": "maritime",
            "accent": "red",
            "tag": "IRAN CLAIM",
            "headline": "Iran claims five tankers caught fire in Hormuz",
            "summary": (
                "Tehran says blazes broke out during ship-to-ship transfers; unconfirmed."
            ),
        },
    ],
    "columns": [
        {
            "title": "MIDDLE EAST & EUROPE",
            "accent": "red",
            "items": [
                {
                    "region": "DIPLOMACY",
                    "category": "conflict",
                    "headline": "CIA: Putin unlikely to seek peace before spring 2027",
                    "summary": "Agency chief sees no near-term Russian push for a Ukraine peace deal.",
                },
                {
                    "region": "ISRAEL",
                    "category": "election",
                    "headline": "Eisenkot races Sunday deadline to form government",
                    "summary": "Israeli political leader faces a tight Sunday cutoff to build a coalition.",
                },
                {
                    "region": "LEBANON",
                    "category": "conflict",
                    "headline": "Aoun urges calm after Hezbollah protests",
                    "summary": "President calls for de-escalation after supporter protests injure personnel.",
                },
            ],
        },
        {
            "title": "ASIA-PACIFIC",
            "accent": "teal",
            "items": [
                {
                    "region": "CHINA",
                    "category": "hazard",
                    "headline": "Highway tunnel truck fire kills 26 in Fujian",
                    "summary": "Deadly tunnel blaze claims 26 lives, most of them bus passengers.",
                },
                {
                    "region": "INDONESIA",
                    "category": "conflict",
                    "headline": "Papua toll hits 62; East Java collapse kills 3",
                    "summary": "Police say Papua violence killed 62 this week; 3 die in East Java market collapse.",
                },
                {
                    "region": "CHINA–JAPAN",
                    "category": "maritime",
                    "headline": "Beijing says boat expelled from disputed waters",
                    "summary": "China claims its coast guard drove out a Japanese fishing boat.",
                },
            ],
        },
        {
            "title": "AFRICA & MIGRATION",
            "accent": "mustard",
            "items": [
                {
                    "region": "GAMBIA",
                    "category": "election",
                    "headline": "Barrow leads marble-ballot election near 49%",
                    "summary": "Partial results put incumbent ahead with about 49% in marble-ballot voting.",
                },
                {
                    "region": "SENEGAL",
                    "category": "climate",
                    "headline": "About 200 feared dead in Bargny sea tragedy",
                    "summary": "Senegal's president visits bereaved families after the maritime disaster.",
                },
                {
                    "region": "EUROPE",
                    "category": "climate",
                    "headline": "Three migrants die in English Channel",
                    "summary": "Three deaths reported across two days of English Channel crossings.",
                },
            ],
        },
        {
            "title": "AMERICAS & PACIFIC",
            "accent": "slate",
            "items": [
                {
                    "region": "VENEZUELA · BRAZIL",
                    "category": "election",
                    "headline": "Nobel laureate Machado's convoy attacked",
                    "summary": "María Corina Machado's convoy hit with stones and bottles; Brazil's Lula undergoes skin, eyelid procedures.",
                },
                {
                    "region": "ECUADOR",
                    "category": "climate",
                    "headline": "El Niño rains trigger floods and landslides",
                    "summary": "Severe storms leave at least 1 dead and 3 missing across affected areas.",
                },
                {
                    "region": "AUSTRALIA",
                    "category": "tech",
                    "headline": "Under-16 social media ban hits 1.5M accounts",
                    "summary": "Youth social media ban takes effect; fatal shark attack suspected in NSW.",
                },
            ],
        },
    ],
    "bottom_strip": [
        {
            "region": "TECH & CYBER",
            "category": "tech",
            "accent": "teal",
            "headline": "AI encryption & cyber alarms",
            "summary": "OpenAI, Anthropic warn of encryption flaws; MI6 cites catastrophic cyber risks.",
        },
        {
            "region": "SCIENCE",
            "category": "science",
            "accent": "teal",
            "headline": "Gaia maps 2 billion stars",
            "summary": "Landmark release charts 2 billion stars across the Milky Way.",
        },
        {
            "region": "ECONOMY",
            "category": "economy",
            "accent": "mustard",
            "headline": "US cuts 6,000 jobs in Nov.",
            "summary": "US employers unexpectedly cut 6,000 payroll jobs in November.",
        },
        {
            "region": "SPORT",
            "category": "sport",
            "accent": "red",
            "headline": "Canada 3–1; World Cup spots",
            "summary": "Canada women beat Jamaica for CONCACAF crown; England & first-timer Iceland qualify.",
        },
        {
            "region": "CULTURE",
            "category": "culture",
            "accent": "mustard",
            "headline": "Palacio del Capricho reopens",
            "summary": "Madrid's historic Palacio del Capricho reopens after restoration.",
        },
    ],
}

# Simplified stylized continental outlines (lat, lon) for original procedural cartography
CONTINENT_POLYGONS: list[list[tuple[float, float]]] = [
    # Africa
    [
        (35.8, -5.5), (37.2, 10.5), (32.8, 13.0), (31.2, 25.0), (31.0, 32.5),
        (22.0, 37.0), (11.8, 43.3), (11.5, 51.2), (2.0, 45.3), (-4.0, 39.7),
        (-15.0, 40.5), (-26.0, 32.8), (-34.5, 20.0), (-29.0, 16.5), (-17.5, 11.8),
        (-5.5, 12.2), (4.5, 9.5), (5.5, -4.0), (10.0, -14.5), (15.0, -17.3),
        (21.5, -17.0), (28.0, -13.0), (33.5, -7.6),
    ],
    # Madagascar
    [(-12.5, 49.3), (-16.0, 50.0), (-25.0, 46.8), (-24.5, 43.8), (-16.0, 44.5)],
    # Europe + Eurasia west
    [
        (36.2, -5.5), (38.8, -9.2), (43.5, -8.8), (43.4, -1.8), (48.4, -4.5),
        (51.0, 1.5), (53.5, 6.5), (57.5, 10.5), (60.0, 5.2), (65.0, 11.5),
        (70.5, 22.0), (69.5, 32.0), (67.5, 42.0), (70.0, 59.0), (73.0, 82.0),
        (75.0, 105.0), (71.5, 135.0), (64.0, 145.0), (53.0, 140.0), (42.5, 131.0),
        (39.0, 121.5), (31.0, 121.8), (22.5, 114.2), (20.5, 106.5), (12.0, 109.2),
        (8.8, 104.8), (13.5, 100.5), (7.5, 99.0), (16.5, 97.5), (22.0, 91.0),
        (21.5, 87.5), (8.2, 77.5), (19.0, 72.8), (24.5, 67.0), (25.5, 61.5),
        (27.0, 56.5), (30.0, 48.5), (24.5, 51.5), (22.5, 59.5), (12.7, 45.0),
        (13.0, 43.3), (28.0, 34.8), (31.5, 34.3), (36.5, 35.8), (36.8, 27.5),
        (41.0, 29.0), (41.5, 41.5), (45.0, 38.0), (46.5, 31.0), (42.5, 27.5),
        (39.5, 22.8), (37.5, 21.5), (45.2, 13.8), (40.5, 18.0), (38.0, 15.6),
        (44.2, 9.0), (43.2, 5.2), (41.0, 1.0), (36.7, -2.5),
    ],
    # British Isles
    [(50.2, -5.2), (51.5, 1.4), (55.5, -1.6), (58.6, -3.2), (57.0, -6.0), (53.5, -4.5)],
    # Japan stylized arc
    [(31.5, 130.5), (35.0, 139.5), (41.0, 141.5), (43.5, 145.0), (42.0, 140.0), (36.0, 136.5), (33.0, 130.0)],
    # Sumatra / Java stylized arc
    [(5.5, 95.3), (-5.8, 105.5), (-8.4, 114.5), (-7.0, 114.0), (-5.5, 105.8), (4.0, 98.0)],
    # Borneo stylized
    [(6.5, 116.5), (1.0, 118.5), (-3.5, 116.0), (-2.5, 110.5), (2.0, 109.5)],
    # Greenland edge
    [(60.0, -44.0), (68.0, -25.0), (77.0, -18.0), (81.0, -35.0), (72.0, -52.0), (63.0, -50.0)],
    # South America northeast edge
    [(10.0, -62.0), (0.0, -50.0), (-6.0, -35.0), (-22.0, -41.0), (-34.0, -53.0), (-25.0, -65.0), (2.0, -70.0)],
]


class FontBook:
    """Resolves local Noto Serif/Sans fonts with safe DejaVu/Liberation fallbacks."""

    CANDIDATES = {
        "serif_black": [
            "/usr/share/fonts/truetype/noto/NotoSerif-Black.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-ExtraBold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ],
        "serif_bold": [
            "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-CondensedBold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ],
        "serif_cond_bold": [
            "/usr/share/fonts/truetype/noto/NotoSerif-CondensedBold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        ],
        "serif_italic": [
            "/usr/share/fonts/truetype/noto/NotoSerif-MediumItalic.ttf",
            "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ],
        "sans_bold": [
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ],
        "sans_cond_bold": [
            "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
        "sans_medium": [
            "/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ],
        "sans_regular": [
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ],
        "sans_cond_regular": [
            "/usr/share/fonts/truetype/noto/NotoSans-Condensed.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ],
        "sans_italic": [
            "/usr/share/fonts/truetype/noto/NotoSans-Italic.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ],
    }

    def __init__(self) -> None:
        self._resolved: dict[str, str | None] = {}
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
        for role, paths in self.CANDIDATES.items():
            chosen = next((p for p in paths if Path(p).is_file()), None)
            self._resolved[role] = chosen

    def get(self, role: str, size_logical: float) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        px = max(8, int(round(size_logical * SCALE)))
        key = (role, px)
        if key not in self._cache:
            path = self._resolved.get(role)
            if path:
                self._cache[key] = ImageFont.truetype(path, px)
            else:
                self._cache[key] = ImageFont.load_default()
        return self._cache[key]


def s(val: float) -> int:
    """Scale logical coordinate/dimension to supersampled canvas pixel."""
    return int(round(val * SCALE))


def sf(val: float) -> float:
    """Scale logical coordinate to float."""
    return val * SCALE


def wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width_px: float,
) -> list[str]:
    """Word-wrap text cleanly to fit within max_width_px."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width_px:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def fit_wrapped_text(
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    role: str,
    text: str,
    max_width_logical: float,
    start_size: float,
    min_size: float,
    max_lines: int,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], float]:
    """Shrink font size gracefully if needed so text fits within max_lines without clipping."""
    max_w_px = sf(max_width_logical)
    size = start_size
    while size >= min_size:
        font = fonts.get(role, size)
        lines = wrap_lines(draw, text, font, max_w_px)
        if len(lines) <= max_lines and all(draw.textlength(ln, font=font) <= max_w_px for ln in lines):
            return font, lines, size
        size -= 0.5
    font = fonts.get(role, min_size)
    lines = wrap_lines(draw, text, font, max_w_px)[:max_lines]
    return font, lines, min_size


def draw_text_block(
    draw: ImageDraw.ImageDraw,
    x_logical: float,
    y_logical: float,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    line_height_logical: float,
    fill: tuple[int, int, int],
) -> float:
    """Draw wrapped lines and return the bottom Y coordinate in logical pixels."""
    y = y_logical
    for line in lines:
        draw.text((s(x_logical), s(y)), line, font=font, fill=fill)
        y += line_height_logical
    return y


def draw_category_icon(
    draw: ImageDraw.ImageDraw,
    category: str,
    cx_l: float,
    cy_l: float,
    size_l: float,
    color: tuple[int, int, int],
) -> None:
    """Draw crisp original procedural vector icons for editorial categories."""
    cx, cy, r = sf(cx_l), sf(cy_l), sf(size_l * 0.48)
    w = max(2, s(1.35))
    w_thin = max(1, s(1.0))

    if category == "conflict":
        # Precision crosshair + inner core
        draw.ellipse((cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78), outline=color, width=w)
        draw.line((cx - r * 1.08, cy, cx - r * 0.42, cy), fill=color, width=w)
        draw.line((cx + r * 0.42, cy, cx + r * 1.08, cy), fill=color, width=w)
        draw.line((cx, cy - r * 1.08, cx, cy - r * 0.42), fill=color, width=w)
        draw.line((cx, cy + r * 0.42, cx, cy + r * 1.08), fill=color, width=w)
        draw.ellipse((cx - r * 0.24, cy - r * 0.24, cx + r * 0.24, cy + r * 0.24), fill=color)

    elif category == "election":
        # Ballot box + ballot card entering slot
        box = (cx - r * 0.85, cy - r * 0.25, cx + r * 0.85, cy + r * 0.88)
        draw.rectangle(box, outline=color, width=w)
        draw.line((cx - r * 0.48, cy - r * 0.25, cx + r * 0.48, cy - r * 0.25), fill=PALETTE["paper"], width=w + 1)
        # Inserted ballot card
        draw.polygon(
            [
                (cx - r * 0.35, cy - r * 0.15),
                (cx - r * 0.35, cy - r * 0.92),
                (cx + r * 0.35, cy - r * 0.92),
                (cx + r * 0.35, cy - r * 0.15),
            ],
            outline=color,
            width=w_thin,
        )
        # Checkmark inside box
        draw.line((cx - r * 0.32, cy + r * 0.32, cx - r * 0.06, cy + r * 0.56), fill=color, width=w)
        draw.line((cx - r * 0.06, cy + r * 0.56, cx + r * 0.38, cy + r * 0.12), fill=color, width=w)

    elif category == "climate":
        # Storm wave + droplet
        drop = [
            (cx, cy - r * 0.95),
            (cx + r * 0.48, cy - r * 0.12),
            (cx, cy + r * 0.22),
            (cx - r * 0.48, cy - r * 0.12),
        ]
        draw.polygon(drop, fill=color)
        # Two stylized wave arcs underneath
        for dy in (0.48, 0.84):
            pts = []
            for i in range(9):
                t = -1.0 + 2.0 * (i / 8.0)
                px = cx + t * r * 0.95
                py = cy + r * dy + math.sin(t * math.pi * 1.5) * r * 0.14
                pts.append((px, py))
            draw.line(pts, fill=color, width=w)

    elif category == "tech":
        # Microchip / circuit node
        core = (cx - r * 0.52, cy - r * 0.52, cx + r * 0.52, cy + r * 0.52)
        draw.rectangle(core, outline=color, width=w)
        draw.rectangle((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18), fill=color)
        for offset in (-0.28, 0.28):
            draw.line((cx + r * offset, cy - r * 0.95, cx + r * offset, cy - r * 0.52), fill=color, width=w_thin)
            draw.line((cx + r * offset, cy + r * 0.52, cx + r * offset, cy + r * 0.95), fill=color, width=w_thin)
            draw.line((cx - r * 0.95, cy + r * offset, cx - r * 0.52, cy + r * offset), fill=color, width=w_thin)
            draw.line((cx + r * 0.52, cy + r * offset, cx + r * 0.95, cy + r * offset), fill=color, width=w_thin)

    elif category == "science":
        # 4-point star + elliptical orbit
        draw.ellipse((cx - r * 0.95, cy - r * 0.42, cx + r * 0.95, cy + r * 0.42), outline=color, width=w_thin)
        star = [
            (cx, cy - r * 0.95),
            (cx + r * 0.22, cy - r * 0.22),
            (cx + r * 0.92, cy),
            (cx + r * 0.22, cy + r * 0.22),
            (cx, cy + r * 0.95),
            (cx - r * 0.22, cy + r * 0.22),
            (cx - r * 0.92, cy),
            (cx - r * 0.22, cy - r * 0.22),
        ]
        draw.polygon(star, fill=color)

    elif category == "sport":
        # Trophy silhouette
        cup = [
            (cx - r * 0.62, cy - r * 0.82),
            (cx + r * 0.62, cy - r * 0.82),
            (cx + r * 0.44, cy + r * 0.08),
            (cx - r * 0.44, cy + r * 0.08),
        ]
        draw.polygon(cup, fill=color)
        draw.arc((cx - r * 0.95, cy - r * 0.72, cx - r * 0.35, cy - r * 0.12), 90, 270, fill=color, width=w_thin)
        draw.arc((cx + r * 0.35, cy - r * 0.72, cx + r * 0.95, cy - r * 0.12), 270, 90, fill=color, width=w_thin)
        draw.line((cx, cy + r * 0.08, cx, cy + r * 0.72), fill=color, width=w)
        draw.line((cx - r * 0.50, cy + r * 0.76, cx + r * 0.50, cy + r * 0.76), fill=color, width=w)

    elif category == "economy":
        # Three ascending/descending editorial bars + trend line
        bars = [(-0.72, -0.15), (-0.18, -0.58), (0.36, 0.12)]
        for bx, top in bars:
            draw.rectangle(
                (cx + r * bx, cy + r * top, cx + r * (bx + 0.34), cy + r * 0.85),
                fill=color,
            )
        draw.line((cx - r * 0.88, cy + r * 0.86, cx + r * 0.88, cy + r * 0.86), fill=color, width=w_thin)

    elif category == "culture":
        # Classical pediment & columns
        draw.polygon(
            [(cx, cy - r * 0.90), (cx + r * 0.90, cy - r * 0.35), (cx - r * 0.90, cy - r * 0.35)],
            fill=color,
        )
        for ox in (-0.54, 0.0, 0.54):
            draw.line((cx + r * ox, cy - r * 0.25, cx + r * ox, cy + r * 0.70), fill=color, width=w)
        draw.line((cx - r * 0.88, cy + r * 0.78, cx + r * 0.88, cy + r * 0.78), fill=color, width=w)

    elif category == "justice":
        # Balanced scales emblem
        draw.line((cx, cy - r * 0.85, cx, cy + r * 0.80), fill=color, width=w)
        draw.line((cx - r * 0.78, cy - r * 0.52, cx + r * 0.78, cy - r * 0.52), fill=color, width=w)
        draw.line((cx - r * 0.42, cy + r * 0.80, cx + r * 0.42, cy + r * 0.80), fill=color, width=w)
        for sx in (-0.72, 0.72):
            draw.line((cx + r * sx, cy - r * 0.52, cx + r * (sx - 0.22), cy + r * 0.12), fill=color, width=w_thin)
            draw.line((cx + r * sx, cy - r * 0.52, cx + r * (sx + 0.22), cy + r * 0.12), fill=color, width=w_thin)
            draw.arc(
                (cx + r * (sx - 0.28), cy - r * 0.06, cx + r * (sx + 0.28), cy + r * 0.32),
                0,
                180,
                fill=color,
                width=w,
            )

    elif category == "maritime":
        # Stylized ship hull + wave
        hull = [
            (cx - r * 0.82, cy + r * 0.05),
            (cx + r * 0.82, cy + r * 0.05),
            (cx + r * 0.58, cy + r * 0.52),
            (cx - r * 0.58, cy + r * 0.52),
        ]
        draw.polygon(hull, fill=color)
        draw.rectangle((cx - r * 0.32, cy - r * 0.58, cx + r * 0.18, cy + r * 0.05), fill=color)
        draw.line((cx - r * 0.88, cy + r * 0.78, cx + r * 0.88, cy + r * 0.78), fill=color, width=w)

    elif category == "hazard":
        # Warning triangle with exclamation bar
        tri = [(cx, cy - r * 0.90), (cx + r * 0.88, cy + r * 0.76), (cx - r * 0.88, cy + r * 0.76)]
        draw.polygon(tri, outline=color, width=w)
        draw.line((cx, cy - r * 0.28, cx, cy + r * 0.26), fill=color, width=w)
        draw.ellipse((cx - r * 0.12, cy + r * 0.42, cx + r * 0.12, cy + r * 0.64), fill=color)

    else:
        draw.ellipse((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), fill=color)


def project_orthographic(
    lat_deg: float,
    lon_deg: float,
    lat0_deg: float,
    lon0_deg: float,
    cx: float,
    cy: float,
    radius: float,
) -> tuple[float, float, float]:
    """Orthographic spherical projection returning (x, y, cos_c visibility)."""
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    lat0 = math.radians(lat0_deg)
    lon0 = math.radians(lon0_deg)
    dlon = lon - lon0

    cos_c = math.sin(lat0) * math.sin(lat) + math.cos(lat0) * math.cos(lat) * math.cos(dlon)
    x = cx + radius * math.cos(lat) * math.sin(dlon)
    y = cy - radius * (
        math.cos(lat0) * math.sin(lat) - math.sin(lat0) * math.cos(lat) * math.cos(dlon)
    )
    return x, y, cos_c


def draw_procedural_globe(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    globe_cfg: dict[str, Any],
    cx_l: float,
    cy_l: float,
    radius_l: float,
) -> None:
    """Render an original editorial orthographic globe with graticule, continents, and flashpoints."""
    cx, cy, r = sf(cx_l), sf(cy_l), sf(radius_l)
    lat0 = float(globe_cfg.get("center_lat", 24.0))
    lon0 = float(globe_cfg.get("center_lon", 38.0))

    # Outer compass bezel ring + degree ticks
    bezel_r = r + sf(9.5)
    draw.ellipse(
        (cx - bezel_r, cy - bezel_r, cx + bezel_r, cy + bezel_r),
        outline=PALETTE["rule"],
        width=s(1.0),
    )
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        inner = r + sf(3.0)
        outer = r + sf(9.5 if deg % 45 == 0 else 6.0)
        tick_color = PALETTE["ink_muted"] if deg % 45 == 0 else PALETTE["rule"]
        draw.line(
            (
                cx + inner * math.cos(rad),
                cy + inner * math.sin(rad),
                cx + outer * math.cos(rad),
                cy + outer * math.sin(rad),
            ),
            fill=tick_color,
            width=s(1.1 if deg % 45 == 0 else 0.8),
        )

    # Render globe interior onto a clipped layer so continents stay cleanly inside sphere
    pad = int(r + sf(12))
    side = pad * 2
    layer = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    ldraw = ImageDraw.Draw(layer)
    lcx, lcy = float(pad), float(pad)

    # Subtle shaded ocean disc (concentric rings for vintage print depth)
    ldraw.ellipse((lcx - r, lcy - r, lcx + r, lcy + r), fill=(*PALETTE["ocean_edge"], 255))
    r_inner = r * 0.94
    ldraw.ellipse(
        (lcx - r_inner - r * 0.03, lcy - r_inner - r * 0.03, lcx + r_inner - r * 0.03, lcy + r_inner - r * 0.03),
        fill=(*PALETTE["ocean"], 255),
    )

    # Latitude & longitude graticule lines
    grat_color = (146, 170, 171, 210)
    eq_color = (96, 134, 136, 235)
    for lat in range(-60, 90, 30):
        seg: list[tuple[float, float]] = []
        color = eq_color if lat == 0 else grat_color
        width = s(1.15 if lat == 0 else 0.8)
        for lon in range(-180, 184, 4):
            px, py, vis = project_orthographic(lat, lon, lat0, lon0, lcx, lcy, r)
            if vis >= -0.02:
                seg.append((px, py))
            else:
                if len(seg) >= 2:
                    ldraw.line(seg, fill=color, width=width)
                seg = []
        if len(seg) >= 2:
            ldraw.line(seg, fill=color, width=width)

    for lon in range(-150, 180, 30):
        seg = []
        for lat in range(-84, 88, 4):
            px, py, vis = project_orthographic(lat, lon, lat0, lon0, lcx, lcy, r)
            if vis >= -0.02:
                seg.append((px, py))
            else:
                if len(seg) >= 2:
                    ldraw.line(seg, fill=grat_color, width=s(0.8))
                seg = []
        if len(seg) >= 2:
            ldraw.line(seg, fill=grat_color, width=s(0.8))

    # Stylized projected landmass polygons (subdivided so limb edges follow sphere smoothly)
    for poly in CONTINENT_POLYGONS:
        projected: list[tuple[float, float]] = []
        visible_count = 0
        n_pts = len(poly)
        for i in range(n_pts):
            lat1, lon1 = poly[i]
            lat2, lon2 = poly[(i + 1) % n_pts]
            steps = max(1, int(math.hypot(lat2 - lat1, lon2 - lon1) / 3.0))
            for k in range(steps):
                t = k / steps
                lat = lat1 + (lat2 - lat1) * t
                lon = lon1 + (lon2 - lon1) * t
                px, py, vis = project_orthographic(lat, lon, lat0, lon0, lcx, lcy, r)
                if vis > 0:
                    visible_count += 1
                    projected.append((px, py))
                elif vis >= -0.25:
                    dx, dy = px - lcx, py - lcy
                    dist = math.hypot(dx, dy)
                    if dist > 0:
                        projected.append((lcx + dx * (r / dist), lcy + dy * (r / dist)))
        if visible_count >= 4 and len(projected) >= 3:
            ldraw.polygon(
                projected,
                fill=(*PALETTE["land"], 245),
                outline=(*PALETTE["land_stroke"], 220),
            )

    # Clip layer strictly to sphere circle
    mask = Image.new("L", (side, side), 0)
    mdraw = ImageDraw.Draw(mask)
    mdraw.ellipse((lcx - r, lcy - r, lcx + r, lcy + r), fill=255)
    img.paste(layer, (int(cx - pad), int(cy - pad)), mask)

    # Crisp dark globe rim
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=PALETTE["ink"], width=s(1.6))

    # Subtle orbital editorial arc crossing the globe
    arc_box = (cx - r * 1.15, cy - r * 0.40, cx + r * 1.15, cy + r * 0.40)
    draw.arc(arc_box, 202, 338, fill=PALETTE["red"], width=s(0.9))

    # Plot dateline flashpoint markers
    for spot in globe_cfg.get("hotspots", []):
        px, py, vis = project_orthographic(
            float(spot["lat"]), float(spot["lon"]), lat0, lon0, cx, cy, r
        )
        if vis <= 0.05:
            continue
        col = PALETTE.get(spot.get("color", "red"), PALETTE["red"])
        if spot.get("primary"):
            for pr in (11.5, 7.2):
                rr = sf(pr)
                draw.ellipse((px - rr, py - rr, px + rr, py + rr), outline=col, width=s(1.2))
            dot_r = sf(3.6)
            draw.ellipse((px - dot_r, py - dot_r, px + dot_r, py + dot_r), fill=col, outline=PALETTE["white"], width=s(1.0))
        else:
            ring_r = sf(5.0)
            dot_r = sf(2.6)
            draw.ellipse((px - ring_r, py - ring_r, px + ring_r, py + ring_r), outline=col, width=s(0.9))
            draw.ellipse((px - dot_r, py - dot_r, px + dot_r, py + dot_r), fill=col, outline=PALETTE["white"], width=s(0.8))

    # Cardinal micro-labels cleanly outside bezel ticks
    card_font = fonts.get("sans_bold", 7.6)
    for txt, dx_l, dy_l in [("N", 0.0, -(radius_l + 14.5)), ("S", 0.0, radius_l + 14.5)]:
        bbox = draw.textbbox((0, 0), txt, font=card_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(
            (cx + sf(dx_l) - tw / 2.0 - bbox[0], cy + sf(dy_l) - th / 2.0 - bbox[1]),
            txt,
            font=card_font,
            fill=PALETTE["ink_muted"],
        )


def draw_badge(
    draw: ImageDraw.ImageDraw,
    fonts: FontBook,
    x_l: float,
    y_l: float,
    text: str,
    bg_color: tuple[int, int, int],
    fg_color: tuple[int, int, int],
    border_color: tuple[int, int, int] | None = None,
    font_size: float = 8.8,
    pad_x: float = 6.0,
    height_l: float = 17.0,
) -> float:
    """Draw a compact rectangular editorial badge and return its right edge X (logical)."""
    font = fonts.get("sans_bold", font_size)
    tw_l = draw.textlength(text, font=font) / SCALE
    w_l = tw_l + pad_x * 2
    rect = (s(x_l), s(y_l), s(x_l + w_l), s(y_l + height_l))
    draw.rectangle(rect, fill=bg_color, outline=border_color, width=s(1.0) if border_color else 0)
    bbox = draw.textbbox((0, 0), text, font=font)
    th_l = (bbox[3] - bbox[1]) / SCALE
    ty_l = y_l + (height_l - th_l) / 2 - (bbox[1] / SCALE)
    draw.text((s(x_l + pad_x), s(ty_l)), text, font=font, fill=fg_color)
    return x_l + w_l


def render_poster(edition: dict[str, Any], output_path: Path) -> None:
    """Generate the 1024x1024 broadsheet poster deterministically."""
    fonts = FontBook()
    img = Image.new("RGB", (CANVAS_SIZE, CANVAS_SIZE), PALETTE["paper"])
    draw = ImageDraw.Draw(img)

    # Outer editorial page frame
    draw.rectangle(
        (s(16), s(16), s(LOGICAL_SIZE - 16), s(LOGICAL_SIZE - 16)),
        outline=PALETTE["rule"],
        width=s(1.0),
    )

    left_x = 28.0
    right_x = LOGICAL_SIZE - 28.0  # 996.0
    content_w = right_x - left_x   # 968.0

    # =========================================================================
    # 1. MASTHEAD (y = 22 .. 144)
    # =========================================================================
    meta_font = fonts.get("sans_bold", 9.0)
    date_font = fonts.get("sans_bold", 11.2)

    draw.text((s(left_x), s(26)), edition["edition_left"], font=meta_font, fill=PALETTE["ink_muted"])

    right_meta = edition["edition_right"]
    rm_w = draw.textlength(right_meta, font=meta_font)
    draw.text((s(right_x) - rm_w, s(26)), right_meta, font=meta_font, fill=PALETTE["ink_muted"])

    # Prominent centered date banner
    date_text = edition["date_label"]
    dw_l = draw.textlength(date_text, font=date_font) / SCALE
    date_x_l = (LOGICAL_SIZE - dw_l) / 2.0
    draw.rectangle(
        (s(date_x_l - 12), s(22), s(date_x_l + dw_l + 12), s(41)),
        fill=PALETTE["red"],
    )
    dbbox = draw.textbbox((0, 0), date_text, font=date_font)
    dth_l = (dbbox[3] - dbbox[1]) / SCALE
    draw.text(
        (s(date_x_l), s(22 + (19.0 - dth_l) / 2.0 - dbbox[1] / SCALE)),
        date_text,
        font=date_font,
        fill=PALETTE["white"],
    )

    # Double top rule
    draw.line((s(left_x), s(45), s(right_x), s(45)), fill=PALETTE["rule_strong"], width=s(2.4))
    draw.line((s(left_x), s(49), s(right_x), s(49)), fill=PALETTE["rule_strong"], width=s(0.9))

    # Main masthead title — fit cleanly across width
    title_text = edition["masthead"]
    title_size = 56.0
    while title_size > 34.0:
        tf = fonts.get("serif_black", title_size)
        if draw.textlength(title_text, font=tf) <= sf(content_w - 24):
            break
        title_size -= 1.0
    title_font = fonts.get("serif_black", title_size)
    tw_px = draw.textlength(title_text, font=title_font)
    tbbox = draw.textbbox((0, 0), title_text, font=title_font)
    th_l = (tbbox[3] - tbbox[1]) / SCALE
    title_y_l = 52.0 + (54.0 - th_l) / 2.0 - (tbbox[1] / SCALE)
    draw.text(((CANVAS_SIZE - tw_px) / 2.0, s(title_y_l)), title_text, font=title_font, fill=PALETTE["ink"])

    # Subtitle bar with editorial diamond ornaments
    draw.line((s(left_x), s(111), s(right_x), s(111)), fill=PALETTE["rule"], width=s(0.9))
    sub_font = fonts.get("serif_italic", 15.8)
    sub_text = edition["subtitle"]
    sw_l = draw.textlength(sub_text, font=sub_font) / SCALE
    sub_x_l = (LOGICAL_SIZE - sw_l) / 2.0
    sbbox = draw.textbbox((0, 0), sub_text, font=sub_font)
    sth_l = (sbbox[3] - sbbox[1]) / SCALE
    draw.text(
        (s(sub_x_l), s(114.0 + (22.0 - sth_l) / 2.0 - sbbox[1] / SCALE)),
        sub_text,
        font=sub_font,
        fill=PALETTE["ink_soft"],
    )
    # Flanking diamonds + fine rules
    for side_dir in (-1, 1):
        dx = sub_x_l - 14.0 if side_dir < 0 else sub_x_l + sw_l + 14.0
        dy = 125.0
        d = 3.6
        draw.polygon(
            [(s(dx), s(dy - d)), (s(dx + d), s(dy)), (s(dx), s(dy + d)), (s(dx - d), s(dy))],
            fill=PALETTE["red"],
        )
        if side_dir < 0:
            draw.line((s(left_x), s(dy), s(dx - 10), s(dy)), fill=PALETTE["rule"], width=s(0.9))
        else:
            draw.line((s(dx + 10), s(dy), s(right_x), s(dy)), fill=PALETTE["rule"], width=s(0.9))

    # Heavy double bottom masthead rule (ink + brick red accent)
    draw.line((s(left_x), s(139), s(right_x), s(139)), fill=PALETTE["rule_strong"], width=s(2.6))
    draw.line((s(left_x), s(143.5), s(right_x), s(143.5)), fill=PALETTE["red"], width=s(1.3))

    # =========================================================================
    # 2. HERO BAND: ASYMMETRIC LEAD STORY + PROCEDURAL GLOBE + 2 MAJOR STORIES
    #    y = 152 .. 384 (h = 232px)
    # =========================================================================
    hero_y0 = 152.0
    hero_y1 = 384.0
    lead_x0 = left_x
    lead_x1 = 626.0  # w = 598px

    # Lead warm parchment panel + crisp top brick-red accent bar
    draw.rectangle(
        (s(lead_x0), s(hero_y0), s(lead_x1), s(hero_y1)),
        fill=PALETTE["paper_alt"],
        outline=PALETTE["rule"],
        width=s(1.0),
    )
    draw.rectangle((s(lead_x0), s(hero_y0), s(lead_x1), s(hero_y0 + 4.0)), fill=PALETTE["red"])

    lead = edition["lead"]
    lx = lead_x0 + 14.0
    ly = hero_y0 + 13.0
    lead_text_w = 356.0

    # Category icon + Lead badge + Unconfirmed pill
    draw_category_icon(draw, lead["category"], lx + 7.5, ly + 8.5, 14.0, PALETTE["red"])
    badge_end = draw_badge(
        draw, fonts, lx + 20.0, ly, lead["badge"], PALETTE["red"], PALETTE["white"], font_size=8.8
    )
    if lead.get("status_tag"):
        draw_badge(
            draw,
            fonts,
            badge_end + 6.0,
            ly,
            lead["status_tag"],
            PALETTE["mustard_light"],
            PALETTE["ink"],
            border_color=PALETTE["mustard"],
            font_size=8.2,
            pad_x=5.5,
        )

    # Lead headline
    lh_font, lh_lines, lh_sz = fit_wrapped_text(
        draw, fonts, "serif_bold", lead["headline"], lead_text_w, 27.5, 20.0, 3
    )
    after_lh = draw_text_block(draw, lx, ly + 25.0, lh_lines, lh_font, lh_sz * 1.16, PALETTE["ink"])

    # Short accent divider under headline
    draw.line((s(lx), s(after_lh + 7.0), s(lx + 68.0), s(after_lh + 7.0)), fill=PALETTE["red"], width=s(2.0))

    # Lead deck
    ld_font, ld_lines, ld_sz = fit_wrapped_text(
        draw, fonts, "sans_regular", lead["deck"], lead_text_w, 12.6, 10.6, 4
    )
    draw_text_block(draw, lx, after_lh + 15.0, ld_lines, ld_font, ld_sz * 1.36, PALETTE["ink_soft"])

    # Bottom dateline inside lead panel
    draw.line((s(lx), s(hero_y1 - 24.0), s(lx + lead_text_w), s(hero_y1 - 24.0)), fill=PALETTE["rule"], width=s(0.9))
    dl_font = fonts.get("sans_bold", 8.4)
    draw.text((s(lx), s(hero_y1 - 18.0)), lead["dateline"], font=dl_font, fill=PALETTE["ink_muted"])

    # Vertical hairline separator between lead text and globe
    draw.line((s(lead_x0 + 382.0), s(hero_y0 + 14.0), s(lead_x0 + 382.0), s(hero_y1 - 12.0)), fill=PALETTE["rule"], width=s(0.9))

    # Procedural Globe inside right side of lead panel (x = 410..626)
    globe_cx = 518.0
    globe_cy = 247.0
    globe_r = 69.0
    draw_procedural_globe(img, draw, fonts, edition["globe"], globe_cx, globe_cy, globe_r)

    # Globe caption + color legend
    cap_font = fonts.get("sans_bold", 8.4)
    cap_text = edition["globe"].get("caption", "GLOBAL FLASHPOINTS")
    cw_l = draw.textlength(cap_text, font=cap_font) / SCALE
    draw.text((s(globe_cx - cw_l / 2.0), s(hero_y1 - 32.0)), cap_text, font=cap_font, fill=PALETTE["ink"])

    leg_font = fonts.get("sans_regular", 7.8)
    legend_items = [("Conflict", PALETTE["red"]), ("Asia/Sea", PALETTE["teal"]), ("Vote", PALETTE["mustard"])]
    total_leg_w = sum(draw.textlength(lbl, font=leg_font) / SCALE + 15.0 for lbl, _ in legend_items) - 5.0
    leg_x = globe_cx - total_leg_w / 2.0
    leg_y = hero_y1 - 18.0
    for lbl, col in legend_items:
        draw.ellipse((s(leg_x), s(leg_y + 2.0), s(leg_x + 6.0), s(leg_y + 8.0)), fill=col)
        draw.text((s(leg_x + 8.5), s(leg_y)), lbl, font=leg_font, fill=PALETTE["ink_muted"])
        leg_x += draw.textlength(lbl, font=leg_font) / SCALE + 15.0

    # Vertical gutter rule between Lead panel and Right Major Column
    draw.line((s(635.0), s(hero_y0), s(635.0), s(hero_y1)), fill=PALETTE["rule"], width=s(1.0))

    # Right Major Stories (2 stacked: PAKISTAN & UKRAINE)
    mr_x0 = 644.0
    mr_w = right_x - mr_x0  # 352px
    major_right = edition["major_right"][:2]
    slot_h = (hero_y1 - hero_y0 - 10.0) / 2.0  # 111px each

    for idx, story in enumerate(major_right):
        sy0 = hero_y0 + idx * (slot_h + 10.0)
        accent = PALETTE.get(story.get("accent", "red"), PALETTE["red"])
        # Left thin accent bar
        draw.rectangle((s(mr_x0), s(sy0 + 2.0), s(mr_x0 + 3.5), s(sy0 + slot_h - 2.0)), fill=accent)

        tx = mr_x0 + 11.0
        tw = mr_w - 13.0
        draw_category_icon(draw, story["category"], tx + 6.5, sy0 + 9.0, 12.5, accent)
        lbl_font = fonts.get("sans_bold", 9.2)
        draw.text((s(tx + 17.0), s(sy0 + 3.0)), story["region"], font=lbl_font, fill=accent)

        hf, hlines, hsz = fit_wrapped_text(draw, fonts, "serif_bold", story["headline"], tw, 16.5, 13.5, 2)
        ay = draw_text_block(draw, tx, sy0 + 18.0, hlines, hf, hsz * 1.18, PALETTE["ink"])

        bf, blines, bsz = fit_wrapped_text(draw, fonts, "sans_regular", story["summary"], tw, 11.3, 9.8, 3)
        draw_text_block(draw, tx, ay + 4.0, blines, bf, bsz * 1.30, PALETTE["ink_soft"])

        if idx == 0:
            mid_y = sy0 + slot_h + 5.0
            draw.line((s(mr_x0), s(mid_y), s(right_x), s(mid_y)), fill=PALETTE["rule"], width=s(1.0))

    # =========================================================================
    # 3. MIDDLE MAJOR DISPATCHES: 2 WIDE FEATURE CARDS (UNITED STATES & HORMUZ)
    #    y = 393 .. 475 (h = 82px)
    # =========================================================================
    mid_y0 = 393.0
    mid_y1 = 475.0
    gap_mid = 14.0
    card_w = (content_w - gap_mid) / 2.0  # 477px each

    for idx, story in enumerate(edition["major_mid"][:2]):
        cx0 = left_x + idx * (card_w + gap_mid)
        cx1 = cx0 + card_w
        accent = PALETTE.get(story.get("accent", "teal"), PALETTE["teal"])

        draw.rectangle(
            (s(cx0), s(mid_y0), s(cx1), s(mid_y1)),
            fill=PALETTE["paper_alt"],
            outline=PALETTE["rule"],
            width=s(1.0),
        )
        draw.rectangle((s(cx0), s(mid_y0), s(cx0 + 4.5), s(mid_y1)), fill=accent)

        tx = cx0 + 14.0
        tw = card_w - 26.0
        draw_category_icon(draw, story["category"], tx + 7.0, mid_y0 + 15.0, 13.0, accent)
        reg_font = fonts.get("sans_bold", 9.2)
        draw.text((s(tx + 18.0), s(mid_y0 + 9.0)), story["region"], font=reg_font, fill=accent)

        if story.get("tag"):
            rw_l = draw.textlength(story["region"], font=reg_font) / SCALE
            draw_badge(
                draw,
                fonts,
                tx + 25.0 + rw_l,
                mid_y0 + 7.5,
                story["tag"],
                PALETTE["paper"],
                PALETTE["ink_soft"],
                border_color=accent,
                font_size=7.8,
                pad_x=5.0,
                height_l=14.5,
            )

        hf, hlines, hsz = fit_wrapped_text(draw, fonts, "serif_bold", story["headline"], tw, 16.4, 13.2, 2)
        ay = draw_text_block(draw, tx, mid_y0 + 27.5, hlines, hf, hsz * 1.16, PALETTE["ink"])

        bf, blines, bsz = fit_wrapped_text(draw, fonts, "sans_regular", story["summary"], tw, 11.4, 9.6, 2)
        draw_text_block(draw, tx, ay + 4.0, blines, bf, bsz * 1.26, PALETTE["ink_soft"])

    # Crisp divider above regional grid
    draw.line((s(left_x), s(485), s(right_x), s(485)), fill=PALETTE["rule_strong"], width=s(1.6))

    # =========================================================================
    # 4. REGIONAL DISPATCH GRID: 4 COLUMNS x 3 STORIES = 12 STORIES
    #    y = 493 .. 842 (h = 349px)
    # =========================================================================
    grid_y0 = 493.0
    grid_y1 = 842.0
    cols = edition["columns"][:4]
    col_gutter = 14.0
    col_w = (content_w - col_gutter * (len(cols) - 1)) / len(cols)  # 231.5px

    hdr_h = 22.0
    items_y0 = grid_y0 + hdr_h + 7.0
    items_avail_h = grid_y1 - items_y0  # 312px -> 104px per story

    for c_idx, col in enumerate(cols):
        cx0 = left_x + c_idx * (col_w + col_gutter)
        cx1 = cx0 + col_w
        accent = PALETTE.get(col.get("accent", "ink"), PALETTE["ink"])

        # Vertical hairline between columns
        if c_idx > 0:
            gx = cx0 - col_gutter / 2.0
            draw.line((s(gx), s(grid_y0), s(gx), s(grid_y1)), fill=PALETTE["rule"], width=s(0.9))

        # Column header banner
        draw.rectangle((s(cx0), s(grid_y0), s(cx1), s(grid_y0 + hdr_h)), fill=accent)
        hdr_font = fonts.get("sans_cond_bold", 10.2)
        hbbox = draw.textbbox((0, 0), col["title"], font=hdr_font)
        hth_l = (hbbox[3] - hbbox[1]) / SCALE
        draw.text(
            (s(cx0 + 7.5), s(grid_y0 + (hdr_h - hth_l) / 2.0 - hbbox[1] / SCALE)),
            col["title"],
            font=hdr_font,
            fill=PALETTE["white"],
        )

        items = col.get("items", [])[:3]
        item_h = items_avail_h / max(1, len(items))
        for i_idx, item in enumerate(items):
            iy0 = items_y0 + i_idx * item_h
            # Icon + Region micro-label
            draw_category_icon(draw, item["category"], cx0 + 6.5, iy0 + 7.0, 11.5, accent)
            tag_font = fonts.get("sans_bold", 8.8)
            draw.text((s(cx0 + 16.0), s(iy0 + 1.5)), item["region"], font=tag_font, fill=accent)

            # Headline (bold condensed serif for high editorial density + legibility)
            hf, hlines, hsz = fit_wrapped_text(
                draw, fonts, "serif_cond_bold", item["headline"], col_w - 2.0, 13.6, 11.4, 2
            )
            ay = draw_text_block(draw, cx0, iy0 + 15.5, hlines, hf, hsz * 1.18, PALETTE["ink"])

            # Concise context lines
            bf, blines, bsz = fit_wrapped_text(
                draw, fonts, "sans_regular", item["summary"], col_w - 2.0, 10.4, 9.0, 3
            )
            draw_text_block(draw, cx0, ay + 2.5, blines, bf, bsz * 1.28, PALETTE["ink_soft"])

            # Hairline between items
            if i_idx < len(items) - 1:
                sep_y = iy0 + item_h - 5.5
                draw.line((s(cx0), s(sep_y), s(cx1), s(sep_y)), fill=PALETTE["rule"], width=s(0.85))

    # =========================================================================
    # 5. BOTTOM THEMATIC STRIP: TECH, SCIENCE, ECONOMY, SPORT, CULTURE (5 CARDS)
    #    y = 852 .. 955 (h = 103px)
    # =========================================================================
    strip_y0 = 852.0
    strip_y1 = 955.0
    draw.rectangle(
        (s(left_x), s(strip_y0), s(right_x), s(strip_y1)),
        fill=PALETTE["paper_band"],
        outline=PALETTE["rule"],
        width=s(1.0),
    )
    draw.line((s(left_x), s(strip_y0), s(right_x), s(strip_y0)), fill=PALETTE["rule_strong"], width=s(1.8))

    strip_items = edition["bottom_strip"][:5]
    sw_each = content_w / max(1, len(strip_items))

    for s_idx, item in enumerate(strip_items):
        sx0 = left_x + s_idx * sw_each
        sx1 = sx0 + sw_each
        accent = PALETTE.get(item.get("accent", "teal"), PALETTE["teal"])

        if s_idx > 0:
            draw.line((s(sx0), s(strip_y0 + 8.0), s(sx0), s(strip_y1 - 8.0)), fill=PALETTE["rule"], width=s(0.9))

        # Top micro accent bar per tile
        draw.rectangle((s(sx0 + 9.0), s(strip_y0 + 1.8), s(sx0 + 48.0), s(strip_y0 + 4.4)), fill=accent)

        tx = sx0 + 9.5
        tw = sw_each - 18.0
        draw_category_icon(draw, item["category"], tx + 6.5, strip_y0 + 16.0, 12.0, accent)
        cat_font = fonts.get("sans_bold", 8.6)
        draw.text((s(tx + 16.0), s(strip_y0 + 10.5)), item["region"], font=cat_font, fill=accent)

        hf, hlines, hsz = fit_wrapped_text(
            draw, fonts, "serif_cond_bold", item["headline"], tw, 12.6, 10.6, 2
        )
        ay = draw_text_block(draw, tx, strip_y0 + 25.0, hlines, hf, hsz * 1.15, PALETTE["ink"])

        bf, blines, bsz = fit_wrapped_text(
            draw, fonts, "sans_cond_regular", item["summary"], tw, 10.3, 8.8, 3
        )
        draw_text_block(draw, tx, ay + 2.5, blines, bf, bsz * 1.24, PALETTE["ink_soft"])

    # =========================================================================
    # 6. ATTRIBUTION FOOTER (y = 962 .. 1004)
    # =========================================================================
    draw.line((s(left_x), s(962), s(right_x), s(962)), fill=PALETTE["rule_strong"], width=s(1.1))
    draw.line((s(left_x), s(964.5), s(right_x), s(964.5)), fill=PALETTE["rule"], width=s(0.7))

    src_font = fonts.get("sans_medium", 9.6)
    note_font = fonts.get("sans_italic", 9.2)

    src_text = edition["footer_sources"]
    note_text = edition["footer_note"]

    draw.text((s(left_x), s(971)), src_text, font=src_font, fill=PALETTE["ink_soft"])
    nw_px = draw.textlength(note_text, font=note_font)
    draw.text((s(right_x) - nw_px, s(971.5)), note_text, font=note_font, fill=PALETTE["ink_muted"])

    edition_sig = f"{edition['masthead']} · {edition['date_label']}"
    sig_font = fonts.get("sans_bold", 8.2)
    sig_w = draw.textlength(edition_sig, font=sig_font)
    draw.text(((CANVAS_SIZE - sig_w) / 2.0, s(988)), edition_sig, font=sig_font, fill=PALETTE["ink_muted"])

    # Downsample cleanly to exact 1024x1024 and save deterministically
    final_img = img.resize((LOGICAL_SIZE, LOGICAL_SIZE), Image.Resampling.LANCZOS)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path, format="PNG", optimize=True, compress_level=9)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a deterministic 1024x1024 editorial world news poster."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=None,
        help="Optional JSON file overriding the built-in 6 Dec 2026 edition data.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "entry.png",
        help="Destination PNG path (defaults to entry.png next to this script).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.data is not None:
        edition = json.loads(args.data.read_text(encoding="utf-8"))
    else:
        edition = DEFAULT_EDITION
    render_poster(edition, args.output)


if __name__ == "__main__":
    main()
