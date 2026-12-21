"""
Self-contained 3D Isometric Contribution City SVG Generator.
Fetches real contribution history (zero tokens, Python stdlib only) and renders
matching Obsidian Neon Dark & Crisp Light 3D isometric skyscraper city SVGs.
"""
import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

USERNAME = os.environ.get("GITHUB_USER", "Pranshmish")
OUT_DIR = "profile-3d-contrib"
API_URL = f"https://github-contributions-api.jogruber.de/v4/{USERNAME}?y=last"


def fetch_contributions():
    req = urllib.request.Request(API_URL, headers={"User-Agent": "pranshmish-3d-city"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("contributions", []), data.get("total", {}).get("lastYear", 0)


def compute_stats(days):
    total = sum(d.get("count", 0) for d in days)
    max_day = max((d.get("count", 0) for d in days), default=0)
    active_days = sum(1 for d in days if d.get("count", 0) > 0)
    best_streak = cur = 0
    for d in days:
        if d.get("count", 0) > 0:
            cur += 1
            if cur > best_streak:
                best_streak = cur
        else:
            cur = 0
    return total, max_day, active_days, best_streak


def render_city(days, total_year, dark=True):
    # Organize into columns (weeks) x rows (0..6 Sun..Sat)
    parsed = []
    for d in days:
        dt = datetime.strptime(d["date"], "%Y-%m-%d")
        parsed.append((dt, d.get("count", 0), d.get("level", 0)))
    parsed.sort(key=lambda x: x[0])

    # Build week grid aligned by weekday (Sun=0..Sat=6)
    weeks = []
    cur_week = [None] * 7
    for dt, count, level in parsed:
        wd = (dt.weekday() + 1) % 7  # Sun=0..Sat=6
        if wd == 0 and any(cur_week):
            weeks.append(cur_week)
            cur_week = [None] * 7
        cur_week[wd] = (dt, count, level)
    if any(cur_week):
        weeks.append(cur_week)

    # Keep last 52 weeks for crisp isometric framing
    weeks = weeks[-52:]
    num_w = len(weeks)
    total, max_day, active_days, best_streak = compute_stats(days)

    if dark:
        bg0, bg1, border = "#040406", "#0B0C10", "rgba(255,255,255,0.16)"
        plate_top, plate_l, plate_r = "#101218", "#0A0B0F", "#050507"
        title_col, sub_col, hud_bg = "#FFFFFF", "#94A3B8", "rgba(12,13,18,0.88)"
        # level 0..4 (top, left, right) — Matte Carbon -> Molten Crimson -> Solar Amber -> Electric Ice -> White Ice
        palette = [
            ("#171923", "#0F1118", "#0A0B10"),  # 0
            ("#9D174D", "#6E0F35", "#4A0A23"),  # 1
            ("#FF2E63", "#B81943", "#7F102E"),  # 2
            ("#FF8A3D", "#B85818", "#7D390D"),  # 3
            ("#00D4FF", "#0489A8", "#035E75"),  # 4
        ]
        accent = "#00D4FF"
        accent2 = "#FF2E63"
        glow_col = "#FF2E63"
    else:
        bg0, bg1, border = "#FFFFFF", "#F1F5F9", "rgba(37,99,235,0.22)"
        plate_top, plate_l, plate_r = "#E2E8F0", "#CBD5E1", "#94A3B8"
        title_col, sub_col, hud_bg = "#0F172A", "#475569", "rgba(255,255,255,0.92)"
        palette = [
            ("#EDF2F7", "#DCE4EE", "#CBD5E1"),
            ("#93C5FD", "#60A5FA", "#3B82F6"),
            ("#3B82F6", "#2563EB", "#1D4ED8"),
            ("#06B6D4", "#0891B2", "#0E7490"),
            ("#10B981", "#059669", "#047857"),
        ]
        accent = "#2563EB"
        accent2 = "#059669"
        glow_col = "#2563EB"

    # Isometric projection constants
    # Each tile has half-width hw, half-height hh
    W, H = 1180, 460
    hw, hh = 9.2, 4.7
    # Center the 52x7 grid nicely on the canvas
    # Top-left corner (w=0, r=0) -> shifted so center (w=26, r=3) sits around (590, 268)
    origin_x = 590 - (num_w / 2 - 3.5) * hw
    origin_y = 286 - (num_w / 2 + 3.5) * hh

    def iso(w, r):
        return origin_x + (w - r) * hw, origin_y + (w + r) * hh

    # Base plinth platform beneath the grid
    p_top = iso(-0.8, -0.8)
    p_right = iso(num_w - 0.2, -0.8)
    p_bottom = iso(num_w - 0.2, 6.8)
    p_left = iso(-0.8, 6.8)
    ph = 14
    plinth = (
        f'<polygon points="{p_left[0]:.1f},{p_left[1]:.1f} {p_bottom[0]:.1f},{p_bottom[1]:.1f} '
        f'{p_bottom[0]:.1f},{p_bottom[1]+ph:.1f} {p_left[0]:.1f},{p_left[1]+ph:.1f}" fill="{plate_l}"/>'
        f'<polygon points="{p_right[0]:.1f},{p_right[1]:.1f} {p_bottom[0]:.1f},{p_bottom[1]:.1f} '
        f'{p_bottom[0]:.1f},{p_bottom[1]+ph:.1f} {p_right[0]:.1f},{p_right[1]+ph:.1f}" fill="{plate_r}"/>'
        f'<polygon points="{p_top[0]:.1f},{p_top[1]:.1f} {p_right[0]:.1f},{p_right[1]:.1f} '
        f'{p_bottom[0]:.1f},{p_bottom[1]:.1f} {p_left[0]:.1f},{p_left[1]:.1f}" '
        f'fill="{plate_top}" stroke="{accent}" stroke-opacity="0.32" stroke-width="1"/>'
    )

    # Render back-to-front (painter's algorithm: increasing w + r)
    cells = []
    for w_idx, week in enumerate(weeks):
        for r_idx, item in enumerate(week):
            if item is not None:
                cells.append((w_idx + r_idx, w_idx, r_idx, item))
    cells.sort(key=lambda c: (c[0], c[1]))

    tw, th = hw * 0.84, hh * 0.84
    blocks = []
    month_labels = []
    seen_months = set()
    for _, w_idx, r_idx, (dt, count, level) in cells:
        cx, cy = iso(w_idx, r_idx)
        lvl = max(0, min(4, int(level)))
        top_c, left_c, right_c = palette[lvl]
        if count <= 0:
            bh = 2.5
        else:
            bh = 7 + min(92, (count / max(1, max_day)) * 80 + lvl * 5)

        t = (cx, cy - th - bh)
        r = (cx + tw, cy - bh)
        b = (cx, cy + th - bh)
        l = (cx - tw, cy - bh)

        left_poly = f"{l[0]:.1f},{l[1]:.1f} {b[0]:.1f},{b[1]:.1f} {b[0]:.1f},{cy+th:.1f} {l[0]:.1f},{cy:.1f}"
        right_poly = f"{r[0]:.1f},{r[1]:.1f} {b[0]:.1f},{b[1]:.1f} {b[0]:.1f},{cy+th:.1f} {r[0]:.1f},{cy:.1f}"
        top_poly = f"{t[0]:.1f},{t[1]:.1f} {r[0]:.1f},{r[1]:.1f} {b[0]:.1f},{b[1]:.1f} {l[0]:.1f},{l[1]:.1f}"
        stroke_attr = ' stroke="rgba(255,255,255,0.16)" stroke-width="0.35"' if lvl >= 3 else ""

        if lvl >= 2:
            # Subtle breathing glow animation on taller neon skyscrapers
            delay = ((w_idx * 7 + r_idx) % 15) * 0.12
            blocks.append(
                f'<g>'
                f'<polygon points="{left_poly}" fill="{left_c}"/>'
                f'<polygon points="{right_poly}" fill="{right_c}"/>'
                f'<polygon points="{top_poly}" fill="{top_c}"{stroke_attr}>'
                f'<animate attributeName="opacity" values="0.86;1;0.86" dur="3.4s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'</polygon>'
                f'</g>'
            )
        else:
            blocks.append(
                f'<polygon points="{left_poly}" fill="{left_c}"/>'
                f'<polygon points="{right_poly}" fill="{right_c}"/>'
                f'<polygon points="{top_poly}" fill="{top_c}"/>'
            )

        # Month labels along the front-right edge (row 6)
        if r_idx == 6 and dt.day <= 7:
            ym = (dt.year, dt.month)
            if ym not in seen_months and len(seen_months) < 12:
                seen_months.add(ym)
                mx, my = iso(w_idx, 7.6)
                month_labels.append(
                    f'<text x="{mx:.1f}" y="{my + 16:.1f}" font-family="\'SF Mono\',monospace" '
                    f'font-size="9" fill="{sub_col}" text-anchor="middle">{dt.strftime("%b").upper()}</text>'
                )

    display_total = max(total, total_year)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <linearGradient id="c3Bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg0}"/>
      <stop offset="50%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg0}"/>
    </linearGradient>
    <radialGradient id="c3Glow" cx="50%" cy="54%" r="48%">
      <stop offset="0%" stop-color="{glow_col}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{bg0}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="c3Bar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF2E63"/>
      <stop offset="50%" stop-color="#F8FAFC"/>
      <stop offset="100%" stop-color="#00D4FF"/>
    </linearGradient>
    <filter id="c3Soft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <clipPath id="c3Clip"><rect width="{W}" height="{H}" rx="16" ry="16"/></clipPath>
  </defs>
  <g clip-path="url(#c3Clip)">
    <rect width="{W}" height="{H}" fill="url(#c3Bg)"/>
    <rect width="{W}" height="{H}" fill="url(#c3Glow)"/>
    <rect x="0.6" y="0.6" width="{W-1.2}" height="{H-1.2}" rx="16" ry="16" fill="none" stroke="{border}" stroke-width="1"/>

    <!-- Header -->
    <circle cx="30" cy="30" r="3.6" fill="{accent2}" filter="url(#c3Soft)">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="44" y="34" font-family="'SF Mono','Fira Code',monospace" font-size="12" fill="{title_col}" font-weight="700" letter-spacing="1.8">3D ISOMETRIC CONTRIBUTION CITY</text>
    <text x="1148" y="34" font-family="'SF Mono',monospace" font-size="10.2" fill="{sub_col}" text-anchor="end">@{USERNAME}  ·  LAST 52 WEEKS  ·  LIVE DATA</text>

    <!-- HUD Metric Cards (Top Left & Right) -->
    <g transform="translate(28, 56)">
      <rect width="174" height="58" rx="10" fill="{hud_bg}" stroke="{accent}" stroke-opacity="0.34" stroke-width="1"/>
      <text x="14" y="21" font-family="'SF Mono',monospace" font-size="8.8" fill="{accent}" font-weight="700" letter-spacing="1.2">TOTAL CONTRIBUTIONS</text>
      <text x="14" y="46" font-family="'Inter','Segoe UI',sans-serif" font-size="24" fill="{title_col}" font-weight="800">{display_total:,}</text>
    </g>
    <g transform="translate(214, 56)">
      <rect width="132" height="58" rx="10" fill="{hud_bg}" stroke="#FF8A3D" stroke-opacity="0.45" stroke-width="1"/>
      <text x="14" y="21" font-family="'SF Mono',monospace" font-size="8.8" fill="#FF8A3D" font-weight="700" letter-spacing="1.2">BEST STREAK</text>
      <text x="14" y="46" font-family="'Inter','Segoe UI',sans-serif" font-size="24" fill="{title_col}" font-weight="800">{best_streak}d</text>
    </g>
    <g transform="translate(978, 56)">
      <rect width="174" height="58" rx="10" fill="{hud_bg}" stroke="{accent2}" stroke-opacity="0.38" stroke-width="1"/>
      <text x="14" y="21" font-family="'SF Mono',monospace" font-size="8.8" fill="{accent2}" font-weight="700" letter-spacing="1.2">PEAK DAY / ACTIVE</text>
      <text x="14" y="46" font-family="'Inter','Segoe UI',sans-serif" font-size="22" fill="{title_col}" font-weight="800">{max_day} <tspan font-size="13" fill="{sub_col}" font-weight="600">/ {active_days}d</tspan></text>
    </g>

    <!-- 3D Plinth & Contribution Skyscrapers -->
    {plinth}
    {"".join(blocks)}
    {"".join(month_labels)}

    <!-- Legend -->
    <g transform="translate(28, 418)" font-family="'SF Mono',monospace" font-size="9" fill="{sub_col}">
      <text x="0" y="9">INTENSITY:</text>
      <rect x="68" y="1" width="12" height="10" rx="2" fill="{palette[0][0]}"/>
      <rect x="84" y="1" width="12" height="10" rx="2" fill="{palette[1][0]}"/>
      <rect x="100" y="1" width="12" height="10" rx="2" fill="{palette[2][0]}"/>
      <rect x="116" y="1" width="12" height="10" rx="2" fill="{palette[3][0]}"/>
      <rect x="132" y="1" width="12" height="10" rx="2" fill="{palette[4][0]}"/>
      <text x="152" y="9">LOW -&gt; PEAK</text>
      <text x="1124" y="9" text-anchor="end">AUTO-SYNCED DAILY VIA GITHUB ACTIONS</text>
    </g>

    <rect x="0" y="{H - 4}" width="{W}" height="4" fill="url(#c3Bar)" opacity="0.9"/>
  </g>
</svg>'''


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    days, total_year = fetch_contributions()
    for fname, is_dark in (
        ("profile-night-rainbow.svg", True),
        ("profile-gitblock.svg", False),
    ):
        svg = render_city(days, total_year, dark=is_dark)
        ET.fromstring(svg)
        path = os.path.join(OUT_DIR, fname)
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg + "\n")
        print(f"OK {path} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
