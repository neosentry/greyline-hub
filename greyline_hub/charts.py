"""Small PNG charts for the dashboard panels.

The encoder is the standard library (zlib). Pillow and matplotlib are not
required. Colors match the full-screen mockup: dark panels, no white rules.
"""

from __future__ import annotations

import struct
import zlib

BG = (11, 18, 32)
GRID = (34, 53, 82)
CYAN = (72, 219, 251)
GOLD = (245, 197, 106)
GREEN = (61, 220, 130)
YELLOW = (241, 196, 15)
ORANGE = (255, 159, 67)
RED = (231, 76, 60)
TEXT = (232, 238, 245)


def encode_png(width: int, height: int, rgb: bytes) -> bytes:
    if len(rgb) != width * height * 3:
        raise ValueError("rgb buffer has the wrong size")

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = []
    stride = width * 3
    for y in range(height):
        rows.append(b"\x00" + rgb[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"".join(rows), 6)) + chunk(b"IEND", b"")


class Canvas:
    def __init__(self, width: int, height: int, color: tuple[int, int, int] = BG):
        self.w = width
        self.h = height
        self.buf = bytearray(color * (width * height))

    def pixel(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i : i + 3] = bytes(color)

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        x0, x1 = max(0, min(x0, x1)), min(self.w, max(x0, x1))
        y0, y1 = max(0, min(y0, y1)), min(self.h, max(y0, y1))
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.buf[i : i + len(row)] = row

    def line(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx - dy
        while True:
            self.pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def png(self) -> bytes:
        return encode_png(self.w, self.h, bytes(self.buf))


def _nums(series: list, key: str) -> list[float]:
    out = []
    for row in series or []:
        if not isinstance(row, dict) or row.get(key) is None:
            continue
        try:
            out.append(float(row[key]))
        except (TypeError, ValueError):
            continue
    return out


def _plot(values: list[float], width: int, height: int, color: tuple[int, int, int], bars: bool = False, floor: float | None = None, ceil: float | None = None, log: bool = False) -> bytes:
    canvas = Canvas(width, height)
    pad_l, pad_r, pad_t, pad_b = 8, 8, 8, 8
    canvas.fill_rect(0, 0, width, 1, GRID)
    if len(values) < 2 and not bars:
        return canvas.png()
    if not values:
        return canvas.png()
    lo = floor if floor is not None else min(values)
    hi = ceil if ceil is not None else max(values)
    if log:
        import math

        values = [math.log10(max(v, 1e-9)) for v in values]
        lo, hi = math.log10(1e-9), math.log10(1e-3)
    if hi <= lo:
        hi = lo + 1
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    for frac in (0.25, 0.5, 0.75):
        y = pad_t + int(plot_h * frac)
        canvas.line(pad_l, y, width - pad_r, y, GRID)
    if bars:
        slot = max(1, plot_w // max(1, len(values)))
        for index, value in enumerate(values):
            t = (value - lo) / (hi - lo)
            bar_h = max(1, int(plot_h * max(0.0, min(1.0, t))))
            x = pad_l + index * slot
            tone = color
            if color == GREEN:
                tone = GREEN if value < 4 else YELLOW if value < 5 else ORANGE if value < 6 else RED
            canvas.fill_rect(x, height - pad_b - bar_h, x + max(1, slot - 1), height - pad_b, tone)
    else:
        pts = []
        span = max(1, len(values) - 1)
        for index, value in enumerate(values):
            t = (value - lo) / (hi - lo)
            x = pad_l + int(plot_w * index / span)
            y = pad_t + int(plot_h * (1 - max(0.0, min(1.0, t))))
            pts.append((x, y))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            canvas.line(x0, y0, x1, y1, color)
            canvas.line(x0, y0 + 1, x1, y1 + 1, color)
    return canvas.png()


def chart_pngs(space_weather: dict) -> dict[str, bytes]:
    series = (space_weather or {}).get("series") or {}
    kp = _nums(series.get("kp"), "v")
    xray = _nums(series.get("xray"), "v")
    sfi = _nums(series.get("sfi"), "v")
    ssn = _nums(series.get("ssn"), "v")
    wind = series.get("wind") or []
    speed = _nums(wind, "speed")
    files = {
        "data/charts/kp.png": _plot(kp or [0], 340, 250, GREEN, bars=True, floor=0, ceil=9),
        "data/charts/xray.png": _plot(xray or [1e-8], 340, 250, ORANGE, log=True),
        "data/charts/sfi.png": _plot(sfi or [70], 340, 250, CYAN, floor=60, ceil=max(sfi + [80]) + 10),
        "data/charts/ssn.png": _plot(ssn or [0], 340, 280, GOLD, bars=True, floor=0, ceil=max(ssn + [1])),
        "data/charts/wind.png": _plot(speed or [300], 460, 280, CYAN, floor=200, ceil=max(speed + [400])),
    }
    return files
