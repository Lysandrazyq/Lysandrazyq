#!/usr/bin/env python3
"""Create Chinese-localized copies of 3D contribution SVGs for the CN profile README."""
from pathlib import Path

ROOT = Path("profile-3d-contrib")
TARGETS = ["profile-green.svg", "profile-night-view.svg", "profile-night-rainbow.svg"]

REPLACEMENTS = [
    ('font-family: "Ubuntu",', 'font-family: "PingFang SC", -apple-system, BlinkMacSystemFont, "Ubuntu",'),
    (">Commit<title>", ">提交<title>"),
    (">Issue<title>", ">议题<title>"),
    (">PullReq<title>", ">合并请求<title>"),
    (">Review<title>", ">代码评审<title>"),
    (">Repo<title>", ">仓库<title>"),
    (">other</text>", ">其他</text>"),
    (">contributions</text>", ">次贡献</text>"),
    (">contribution</text>", ">次贡献</text>"),
]

for name in TARGETS:
    src = ROOT / name
    if not src.exists():
        continue
    text = src.read_text(encoding="utf-8")
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    dest = ROOT / name.replace(".svg", "-zh.svg")
    dest.write_text(text, encoding="utf-8")
    print(f"Localized {dest}")
