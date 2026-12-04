"""The logo, drawn hop by hop: python assets/make_logo_animated.py

Writes two files from the geometry of make_logo.py:
- logo_animated.svg: no tile, plays once (the app's sidebar, on load);
- logo.gif: on the dark tile, loops (README, Devpost).
The green node appears, then each line runs to the next hop, which pops in,
from the bottom to the top, the way a disruption travels through the graph.
"""

import math
from pathlib import Path

from make_logo import GREEN, HOPS, START, STROKE, WHITE
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
NODES = [(START, GREEN), *[(hop, WHITE) for hop in HOPS]]
POP, RUN = 0.28, 0.32       # seconds a node takes to pop in, a line to run


def timeline():
    """(kind, index, start, duration): the green node, then line i and node i+1."""
    steps, t = [("node", 0, 0.0, POP)], POP
    for i in range(len(HOPS)):
        steps += [("line", i, t, RUN), ("node", i + 1, t + RUN, POP)]
        t += RUN + POP
    return steps, t


def svg() -> str:
    steps, _ = timeline()
    parts, css = [], []
    points = [START, *HOPS]
    for kind, i, start, duration in steps:
        if kind == "line":
            (x1, y1, _), (x2, y2, _) = points[i], points[i + 1]
            length = math.dist((x1, y1), (x2, y2))
            parts.append(f'<line class="l{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{WHITE}" '
                         f'stroke-width="{STROKE}" stroke-linecap="round" stroke-dasharray="{length:.1f}" '
                         f'stroke-dashoffset="{length:.1f}"/>')
            css.append(f".l{i}{{animation:run {duration}s ease-in-out {start:.2f}s forwards}}")
    for kind, i, start, duration in steps:  # nodes on top of the lines
        if kind == "node":
            (x, y, r), colour = NODES[i]
            parts.append(f'<circle class="n{i}" cx="{x}" cy="{y}" r="{r}" fill="{colour}"/>')
            css.append(f".n{i}{{animation:pop {duration}s cubic-bezier(.3,1.6,.5,1) {start:.2f}s both}}")
    style = ("circle{transform-box:fill-box;transform-origin:center}"
             "@keyframes pop{from{transform:scale(0)}to{transform:scale(1)}}"
             "@keyframes run{to{stroke-dashoffset:0}}"
             "@media (prefers-reduced-motion: reduce){*{animation:none!important;stroke-dashoffset:0}}"
             + "".join(css))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="20 20 92 84" role="img" aria-label="Ripple">'
            f"<style>{style}</style>{''.join(parts)}</svg>\n")


def ease_out_back(k: float) -> float:
    c = 1.70158
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def gif(size: int = 256, fps: int = 30, hold: float = 1.6, tile: str = "#0F1115") -> None:
    steps, total = timeline()
    scale = size * 4 / 128  # draw 4x larger, then shrink: smooth edges
    frames = []
    n = int((total + hold) * fps)
    for f in range(n):
        t = f / fps
        im = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))  # transparent outside the tile
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius=28 * scale, fill=tile)
        points = [START, *HOPS]
        for kind, i, start, duration in steps:
            k = min(max((t - start) / duration, 0), 1)
            if kind == "line" and k > 0:
                (x1, y1, _), (x2, y2, _) = points[i], points[i + 1]
                k = k * k * (3 - 2 * k)
                x, y = x1 + (x2 - x1) * k, y1 + (y2 - y1) * k
                d.line([(x1 * scale, y1 * scale), (x * scale, y * scale)], fill=WHITE, width=round(STROKE * scale))
                for cx, cy in ((x1, y1), (x, y)):  # round caps
                    w = STROKE * scale / 2
                    d.ellipse([cx * scale - w, cy * scale - w, cx * scale + w, cy * scale + w], fill=WHITE)
        for kind, i, start, duration in steps:
            k = min(max((t - start) / duration, 0), 1)
            if kind == "node" and k > 0:
                (x, y, r), colour = NODES[i]
                r = r * scale * ease_out_back(k)
                d.ellipse([x * scale - r, y * scale - r, x * scale + r, y * scale + r], fill=colour)
        small = im.resize((size, size), Image.LANCZOS)
        alpha = small.getchannel("A").point(lambda a: 255 if a > 127 else 0)  # GIF: on or off
        small.putalpha(alpha)
        frames.append(small)
    frames[0].save(HERE / "logo.gif", save_all=True, append_images=frames[1:], duration=round(1000 / fps),
                   loop=0, disposal=2)


if __name__ == "__main__":
    (HERE / "logo_animated.svg").write_text(svg())
    gif()
    print("Wrote", HERE / "logo_animated.svg", "and", HERE / "logo.gif")
