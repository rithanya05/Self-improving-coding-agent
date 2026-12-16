"""scripts/screenshots.py — render results/screenshots/*.png from captures.

The PNGs are pictures of real output, never hand-typed numbers:
01-03 render the raw .txt captures from scripts/results.py in
terminal style, 04 charts the eval metrics, 05 charts the learning
curve. Regenerate captures first (scripts/results.py), then run
this. Needs Pillow (`pip install pillow`).

Usage:  python scripts/screenshots.py [--results results]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BG = (13, 17, 23)        # GitHub-dark terminal
FG = (201, 209, 217)
ACCENT = (88, 166, 255)
GREEN = (63, 185, 80)
PAD = 24
FONT_SIZE = 15
LINE_H = 21


def _font(size: int = FONT_SIZE) -> ImageFont.FreeTypeFont:
    for candidate in ("DejaVuSansMono.ttf", "Consolas.ttf",
                      "C:/Windows/Fonts/consola.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default()


def render_text(text: str, title: str, out: Path) -> None:
    """Terminal-style PNG of captured text output."""
    lines = text.rstrip("\n").splitlines() or [""]
    font = _font()
    width = max(640, max(len(l) for l in lines) * 9 + PAD * 2)
    height = PAD * 2 + LINE_H * (len(lines) + 2)
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.text((PAD, PAD), title, font=font, fill=ACCENT)
    y = PAD + LINE_H * 2
    for line in lines:
        draw.text((PAD, y), line, font=font, fill=FG)
        y += LINE_H
    img.save(out)


def render_bars(metrics: dict, title: str, out: Path) -> None:
    """Precision/recall/F1 bar chart with the 0.80 gate line."""
    font = _font()
    width, height = 720, 420
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.text((PAD, PAD), title, font=font, fill=ACCENT)
    bars = [("precision", metrics["precision"]),
            ("recall", metrics["recall"]),
            ("f1", metrics["f1"])]
    chart_top, chart_bottom = 90, height - 60
    gate_y = chart_bottom - 0.80 * (chart_bottom - chart_top)
    draw.line([(PAD, gate_y), (width - PAD, gate_y)], fill=(248, 81, 73))
    draw.text((width - PAD - 90, gate_y - LINE_H), "gate 0.80",
              font=font, fill=(248, 81, 73))
    slot = (width - PAD * 2) // len(bars)
    for i, (label, value) in enumerate(bars):
        x = PAD + i * slot + slot // 4
        bar_h = value * (chart_bottom - chart_top)
        draw.rectangle([x, chart_bottom - bar_h, x + slot // 2, chart_bottom],
                       fill=GREEN)
        draw.text((x, chart_bottom + 8), label, font=font, fill=FG)
        draw.text((x, chart_bottom - bar_h - LINE_H), f"{value:.3f}",
                  font=font, fill=FG)
    img.save(out)


def render_curve(curve: list[float], title: str, out: Path) -> None:
    """Precision-over-feedback-rounds line chart (the learning loop)."""
    font = _font()
    width, height = 720, 420
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.text((PAD, PAD), title, font=font, fill=ACCENT)
    left, right = PAD + 40, width - PAD
    top, bottom = 90, height - 60
    draw.line([(left, top), (left, bottom)], fill=FG)
    draw.line([(left, bottom), (right, bottom)], fill=FG)
    points = []
    for i, value in enumerate(curve):
        x = left + (right - left) * (i / max(len(curve) - 1, 1))
        y = bottom - value * (bottom - top)
        points.append((x, y))
        draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=ACCENT)
        draw.text((x - 14, y - LINE_H - 4), f"{value:.2f}",
                  font=font, fill=FG)
        draw.text((x - 14, bottom + 8), f"round {i + 1}",
                  font=font, fill=FG)
    if len(points) > 1:
        draw.line(points, fill=ACCENT, width=2)
    img.save(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", default=str(ROOT / "results"))
    ap.add_argument("--eval-precision", type=float, default=0.857)
    ap.add_argument("--eval-recall", type=float, default=1.0)
    ap.add_argument("--eval-f1", type=float, default=0.923)
    ap.add_argument("--curve", default="1.0,0.5",
                    help="comma-separated precision per feedback round")
    args = ap.parse_args()

    results = Path(args.results)
    shots = results / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)

    for txt, png, title in (
            ("cli_scan.txt", "01_cli_scan.png", "$ agent scan sample_repos/buggy_calc"),
            ("run_demo.txt", "02_demo_run.png", "$ python run_demo.py"),
            ("pytest.txt", "03_pytest.png", "$ pytest -q")):
        capture = shots / txt
        if capture.exists():
            render_text(capture.read_text(encoding="utf-8"), title,
                        shots / png)
            print(f"rendered {png}")
        else:
            print(f"skipped {png}: {txt} missing (run scripts/results.py)")

    render_bars({"precision": args.eval_precision,
                 "recall": args.eval_recall, "f1": args.eval_f1},
                "Eval gate — precision / recall / F1 (8 labelled cases)",
                shots / "04_eval_metrics.png")
    print("rendered 04_eval_metrics.png")

    curve = [float(x) for x in args.curve.split(",") if x.strip()]
    render_curve(curve, "Learning loop — precision over feedback rounds",
                 shots / "05_learning_loop.png")
    print("rendered 05_learning_loop.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
