#!/usr/bin/env python3
"""Generate Apple-style bilingual (ZH / EN) light & dark GitHub activity SVGs."""
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Lysandrazyq")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = Path("metrics")
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'PingFang SC', 'Segoe UI', Helvetica, Arial, sans-serif"

LANG_COLORS = {
    "Swift": "#F05138",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Python": "#3572A5",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Shell": "#89E051",
    "Ruby": "#701516",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "C": "#555555",
    "C++": "#F34B7D",
}

def gh_graphql(query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Lysandrazyq-Profile-Metrics",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
        if "errors" in payload and not payload.get("data"):
            raise RuntimeError(payload["errors"])
        return payload["data"]

def fetch_stats() -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    data = gh_graphql(query, {"login": USERNAME})["user"]
    repos = data["repositories"]["nodes"]
    repo_count = data["repositories"]["totalCount"]
    stars = sum(r.get("stargazerCount", 0) for r in repos)

    lang_bytes = {}
    lang_colors = dict(LANG_COLORS)
    for r in repos:
        for edge in r.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = edge["size"]
            lang_bytes[name] = lang_bytes.get(name, 0) + size
            if edge["node"].get("color"):
                lang_colors[name] = edge["node"]["color"]

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    langs = [
        {
            "name": name,
            "pct": (size / total_bytes) * 100.0,
            "color": lang_colors.get(name, "#2468BA"),
        }
        for name, size in top_langs
    ]

    cc = data["contributionsCollection"]
    total_contribs = cc["contributionCalendar"]["totalContributions"]
    days = []
    for w in cc["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            days.append((d["date"], d["contributionCount"]))
    recent_30 = days[-30:] if len(days) >= 30 else days
    active_30 = sum(1 for _, c in recent_30 if c > 0)

    # Current streak
    streak = 0
    cursor = len(days) - 1
    if cursor >= 0 and days[cursor][1] == 0:
        cursor -= 1
    while cursor >= 0 and days[cursor][1] > 0:
        streak += 1
        cursor -= 1

    tz_sh = timezone(timedelta(hours=8))
    updated = datetime.now(tz_sh).strftime("%Y-%m-%d")

    return {
        "repo_count": repo_count,
        "stars": stars,
        "total_contribs": total_contribs,
        "streak": streak,
        "active_30": active_30,
        "recent_30": recent_30,
        "langs": langs,
        "updated": updated,
    }

def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )

def render_svg(stats: dict, lang: str, theme: str) -> str:
    is_light = theme == "light"
    bg = "#FFFFFF" if is_light else "#0E1015"
    surface = "#F6F8FA" if is_light else "#161A22"
    border = "#E5E7EB" if is_light else "#262B36"
    divider = "#E5E7EB" if is_light else "#262B36"
    text1 = "#111827" if is_light else "#F3F4F6"
    muted = "#6B7280" if is_light else "#94A3B8"
    accent = "#2468BA" if is_light else "#5B9BF0"
    track = "#EBEDF0" if is_light else "#1E2430"
    heat = (
        ["#EBEDF0", "#C6DCF7", "#8AB8EE", "#4E8EE0", "#2468BA"]
        if is_light
        else ["#1E2430", "#1C3659", "#24528A", "#3875C4", "#5B9BF0"]
    )

    if lang == "zh":
        title = "GitHub 代码与活跃概览"
        updated_lbl = f"更新于 {stats['updated']}"
        kpis = [
            ("近一年贡献", f"{stats['total_contribs']:,}", accent),
            ("公开仓库", f"{stats['repo_count']:,}", text1),
            ("收获 Star", f"{stats['stars']:,}", text1),
            ("近 30 天活跃", f"{stats['active_30']} 天", text1),
        ]
        lang_heading = "常用编程语言占比"
        act_heading = "近 30 天提交节奏"
        footer = f"GitHub Actions 每日自动生成 · 连续活跃 {stats['streak']} 天"
        unit = "次贡献"
    else:
        title = "GitHub Activity Overview"
        updated_lbl = f"Updated {stats['updated']}"
        kpis = [
            ("Contributions (1Y)", f"{stats['total_contribs']:,}", accent),
            ("Public Repos", f"{stats['repo_count']:,}", text1),
            ("Stars Earned", f"{stats['stars']:,}", text1),
            ("Active (30D)", f"{stats['active_30']}d", text1),
        ]
        lang_heading = "Top Languages"
        act_heading = "30-Day Commit Rhythm"
        footer = f"Auto-generated daily via GitHub Actions · {stats['streak']}-day streak"
        unit = "contributions"

    width, height = 900, 252

    # KPI 4-column strip
    kpi_svg = f'    <rect x="24" y="60" width="852" height="62" rx="10" fill="{surface}"/>\n'
    col_w = 852 / 4.0
    for i, (label, val, col) in enumerate(kpis):
        x = 24 + i * col_w
        if i > 0:
            kpi_svg += f'    <line x1="{x:.0f}" y1="72" x2="{x:.0f}" y2="110" stroke="{divider}" stroke-width="1"/>\n'
        kpi_svg += (
            f'    <text x="{x + 18:.0f}" y="80" fill="{muted}" font-size="11" font-weight="500">{esc(label)}</text>\n'
            f'    <text x="{x + 18:.0f}" y="108" fill="{col}" font-size="19" font-weight="700" style="font-variant-numeric: tabular-nums;">{esc(val)}</text>\n'
        )

    # Left half: stacked language bar + legend (x=24..432)
    bar_x, bar_y, bar_w, bar_h = 24.0, 160.0, 404.0, 10.0
    lang_svg = f'    <text x="24" y="146" fill="{muted}" font-size="11" font-weight="600">{esc(lang_heading)}</text>\n'
    lang_svg += f'    <clipPath id="langClip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/></clipPath>\n'
    lang_svg += f'    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{track}"/>\n'
    lang_svg += '    <g clip-path="url(#langClip)">\n'
    cur_x = bar_x
    for item in stats["langs"]:
        seg_w = max(4.0, bar_w * (item["pct"] / 100.0))
        lang_svg += f'      <rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="{bar_h}" fill="{item["color"]}"/>\n'
        cur_x += seg_w
    lang_svg += '    </g>\n'

    # Language items (2 columns x up to 3 rows)
    for idx, item in enumerate(stats["langs"]):
        col = idx % 2
        row = idx // 2
        lx = 24 + col * 206
        ly = 190 + row * 20
        lang_svg += (
            f'    <circle cx="{lx + 4}" cy="{ly - 4}" r="4" fill="{item["color"]}"/>\n'
            f'    <text x="{lx + 14}" y="{ly}" fill="{text1}" font-size="11.5" font-weight="500">{esc(item["name"])}</text>\n'
            f'    <text x="{lx + 190}" y="{ly}" text-anchor="end" fill="{muted}" font-size="11" style="font-variant-numeric: tabular-nums;">{item["pct"]:.1f}%</text>\n'
        )

    # Right half: 30-day commit rhythm bars (x=468..876)
    rx, rw, rb, rmaxh = 468.0, 408.0, 214.0, 56.0
    act_svg = f'    <text x="{rx:.0f}" y="146" fill="{muted}" font-size="11" font-weight="600">{esc(act_heading)}</text>\n'
    act_svg += f'    <line x1="{rx:.0f}" y1="{rb + 1:.0f}" x2="{rx + rw:.0f}" y2="{rb + 1:.0f}" stroke="{divider}" stroke-width="1"/>\n'
    recent = stats["recent_30"]
    max_c = max((c for _, c in recent), default=1) or 1
    n = max(len(recent), 1)
    step = rw / n
    bw = max(4.0, step - 3.0)
    for i, (d_str, cnt) in enumerate(recent):
        bx = rx + i * step + (step - bw) / 2.0
        if cnt <= 0:
            bh = 4.0
            lv = 0
        else:
            ratio = cnt / max_c
            bh = max(7.0, ratio * rmaxh)
            lv = 4 if ratio >= 0.75 else (3 if ratio >= 0.45 else (2 if ratio >= 0.2 else 1))
        by = rb - bh
        act_svg += (
            f'    <rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="2" fill="{heat[lv]}">'
            f'<title>{esc(d_str)}: {cnt} {esc(unit)}</title></rect>\n'
        )
    if recent:
        act_svg += f'    <text x="{rx:.0f}" y="229" fill="{muted}" font-size="9.5" style="font-variant-numeric: tabular-nums;">{esc(recent[0][0])}</text>\n'
        act_svg += f'    <text x="{rx + rw:.0f}" y="229" text-anchor="end" fill="{muted}" font-size="9.5" style="font-variant-numeric: tabular-nums;">{esc(recent[-1][0])}</text>\n'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">
  <title>{esc(title)}</title>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{bg}" stroke="{border}"/>
  <g font-family="{FONT}">
    <circle cx="28" cy="30" r="5" fill="{accent}"/>
    <text x="40" y="34" fill="{text1}" font-size="14" font-weight="600">{esc(title)}</text>
    <text x="876" y="34" text-anchor="end" fill="{muted}" font-size="11">{esc(updated_lbl)}</text>
    <line x1="24" y1="48" x2="876" y2="48" stroke="{divider}" stroke-width="1"/>
{kpi_svg}
    <line x1="448" y1="138" x2="448" y2="230" stroke="{divider}" stroke-width="1"/>
{lang_svg}{act_svg}
    <text x="24" y="242" fill="{muted}" font-size="10">{esc(footer)}</text>
  </g>
</svg>
'''

def main():
    stats = fetch_stats()
    for lang in ("zh", "en"):
        for theme in ("light", "dark"):
            suffix = "" if theme == "light" else "-dark"
            path = OUT_DIR / f"github-metrics-{lang}{suffix}.svg"
            path.write_text(render_svg(stats, lang, theme), encoding="utf-8")
            print(f"Wrote {path}")

if __name__ == "__main__":
    main()
