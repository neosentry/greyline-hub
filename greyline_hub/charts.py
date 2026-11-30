"""PNG charts for the dashboard panels.

The encoder is the standard library (zlib). Pillow and matplotlib are not
required. Axis titles, ticks, and the current-value readout are rasterized
from a baked glyph atlas (Inter and JetBrains Mono, OFL) so the same pixels
show up in the browser and in the Mac saver.
"""

from __future__ import annotations

import math
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

BG = (11, 18, 32)
GRID = (42, 62, 92)
SPINE = (46, 74, 110)
CYAN = (72, 219, 251)
GOLD = (245, 197, 106)
GREEN = (61, 220, 130)
YELLOW = (241, 196, 15)
ORANGE = (255, 159, 67)
RED = (231, 76, 60)
TEXT = (232, 238, 245)
ACCENT = (159, 211, 255)
MUTED = (139, 155, 176)
ZERO = (150, 168, 188)

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_GLYPH = struct.Struct("<HBBBbb")
_FACE = struct.Struct("<BBbbH")


def shade(color: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(int(BG[i] * (1 - amount) + color[i] * amount) for i in range(3))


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


def decode_png(blob: bytes) -> tuple[int, int, bytes]:
    if not blob.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("not a png")
    pos = 8
    width = height = 0
    idat = b""
    while pos + 8 <= len(blob):
        length = struct.unpack(">I", blob[pos : pos + 4])[0]
        tag = blob[pos + 4 : pos + 8]
        data = blob[pos + 8 : pos + 8 + length]
        if tag == b"IHDR":
            width, height = struct.unpack(">II", data[:8])
        elif tag == b"IDAT":
            idat += data
        elif tag == b"IEND":
            break
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * 3
    out = bytearray()
    cursor = 0
    for _ in range(height):
        if raw[cursor] != 0:
            raise ValueError("only filter 0 is supported")
        cursor += 1
        out += raw[cursor : cursor + stride]
        cursor += stride
    return width, height, bytes(out)


class Canvas:
    def __init__(self, width: int, height: int, color: tuple[int, int, int] = BG):
        self.w = width
        self.h = height
        self.buf = bytearray(color * (width * height))

    def pixel(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i : i + 3] = bytes(color)

    def blend(self, x: int, y: int, alpha: int, color: tuple[int, int, int]) -> None:
        if alpha <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 3
        inv = 255 - alpha
        self.buf[i] = (self.buf[i] * inv + color[0] * alpha) // 255
        self.buf[i + 1] = (self.buf[i + 1] * inv + color[1] * alpha) // 255
        self.buf[i + 2] = (self.buf[i + 2] * inv + color[2] * alpha) // 255

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        x0, x1 = max(0, min(x0, x1)), min(self.w, max(x0, x1))
        y0, y1 = max(0, min(y0, y1)), min(self.h, max(y0, y1))
        if x1 <= x0 or y1 <= y0:
            return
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


class Glyph:
    def __init__(self, width: int, height: int, advance: int, bx: int, by: int, alpha: bytes):
        self.w = width
        self.h = height
        self.advance = advance
        self.bx = bx
        self.by = by
        self.alpha = alpha


class Face:
    def __init__(self, name: str, size: int, ascent: int, descent: int, glyphs: dict[int, Glyph]):
        self.name = name
        self.size = size
        self.ascent = ascent
        self.descent = descent
        self.glyphs = glyphs
        self.gap = glyphs.get(32).advance if 32 in glyphs else size // 3

    def width(self, text: str) -> int:
        total = 0
        for char in text:
            glyph = self.glyphs.get(ord(char))
            total += glyph.advance if glyph else self.gap
        return total

    def draw(self, canvas: Canvas, x: int, baseline: int, text: str, color: tuple[int, int, int]) -> int:
        for char in text:
            glyph = self.glyphs.get(ord(char))
            if glyph is None:
                x += self.gap
                continue
            alpha = glyph.alpha
            for yy in range(glyph.h):
                row = yy * glyph.w
                for xx in range(glyph.w):
                    canvas.blend(x + glyph.bx + xx, baseline + glyph.by + yy, alpha[row + xx], color)
            x += glyph.advance
        return x


_FACES: dict[str, Face] | None = None


def faces() -> dict[str, Face]:
    global _FACES
    if _FACES is not None:
        return _FACES
    path = Path(__file__).resolve().parent / "data" / "font_atlas.bin"
    blob = path.read_bytes()
    if blob[:4] != b"GLF1":
        raise ValueError("font atlas is not GLF1")
    pos = 5
    loaded: dict[str, Face] = {}
    for _ in range(blob[4]):
        name_len = blob[pos]
        pos += 1
        name = blob[pos : pos + name_len].decode("ascii")
        pos += name_len
        size, ascent, descent, _pad, count = _FACE.unpack_from(blob, pos)
        pos += _FACE.size
        glyphs: dict[int, Glyph] = {}
        for _glyph in range(count):
            code, width, height, advance, bx, by = _GLYPH.unpack_from(blob, pos)
            pos += _GLYPH.size
            alpha = blob[pos : pos + width * height]
            pos += width * height
            glyphs[code] = Glyph(width, height, advance, bx, by, alpha)
        loaded[name] = Face(name, size, ascent, descent, glyphs)
    _FACES = loaded
    return loaded


class Plot:
    def __init__(self, canvas: Canvas, x: int, y: int, w: int, h: int):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.w = w
        self.h = h

    def y_px(self, value: float, lo: float, hi: float, log: bool = False) -> int:
        if log:
            value = math.log10(max(value, 1e-12))
            lo, hi = math.log10(max(lo, 1e-12)), math.log10(max(hi, 1e-12))
        span = hi - lo
        t = 0.5 if span <= 0 else (value - lo) / span
        t = max(0.0, min(1.0, t))
        return self.y + int(round(self.h * (1 - t)))

    def x_px(self, when: datetime, start: datetime, end: datetime) -> int:
        span = (end - start).total_seconds()
        if span <= 0:
            return self.x + self.w // 2
        t = (when - start).total_seconds() / span
        t = max(0.0, min(1.0, t))
        return self.x + int(round(self.w * t))

    def fill(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        x0, x1 = max(self.x, min(x0, x1)), min(self.x + self.w, max(x0, x1))
        y0, y1 = max(self.y, min(y0, y1)), min(self.y + self.h, max(y0, y1))
        self.canvas.fill_rect(x0, y0, x1, y1, color)

    def hline(self, y: int, color: tuple[int, int, int]) -> None:
        if self.y <= y <= self.y + self.h:
            self.canvas.line(self.x, y, self.x + self.w, y, color)

    def dashed(self, y: int, color: tuple[int, int, int]) -> None:
        if not self.y <= y <= self.y + self.h:
            return
        x = self.x
        end = self.x + self.w
        while x < end:
            self.canvas.line(x, y, min(x + 5, end), y, color)
            x += 8

    def vline(self, x: int, color: tuple[int, int, int]) -> None:
        if self.x <= x <= self.x + self.w:
            self.canvas.line(x, self.y, x, self.y + self.h, color)

    def spine(self) -> None:
        x, y, w, h = self.x, self.y, self.w, self.h
        self.canvas.line(x, y, x + w, y, SPINE)
        self.canvas.line(x, y + h, x + w, y + h, SPINE)
        self.canvas.line(x, y, x, y + h, SPINE)
        self.canvas.line(x + w, y, x + w, y + h, SPINE)

    def y_tick(self, y: int) -> None:
        self.canvas.line(self.x - 4, y, self.x, y, MUTED)

    def x_tick(self, x: int) -> None:
        self.canvas.line(x, self.y + self.h, x, self.y + self.h + 4, MUTED)


def _header(canvas: Canvas, title: str, values: list[tuple[str, tuple[int, int, int]]]) -> None:
    font = faces()
    title_face = font["title"]
    value_face = font["value"]
    baseline = 8 + title_face.ascent
    right = canvas.w - 10
    for text, color in reversed(values):
        if not text:
            continue
        width = value_face.width(text)
        right -= width
        value_face.draw(canvas, right, baseline, text, color)
        right -= 14
    room = max(40, right - 12)
    shown = title
    if title_face.width(shown) > room and "  ·  " in shown:
        head = shown.split("  ·  ", 1)[0]
        if title_face.width(head) <= room:
            shown = head
    while shown and title_face.width(shown) > room:
        shown = shown.rsplit(" ", 1)[0]
    title_face.draw(canvas, 12, baseline, shown, ACCENT)


def _y_labels(plot: Plot, labels: list[tuple[float, str]], lo: float, hi: float, log: bool = False) -> None:
    face = faces()["tick"]
    for value, text in labels:
        y = plot.y_px(value, lo, hi, log)
        plot.hline(y, GRID)
        plot.y_tick(y)
        width = face.width(text)
        face.draw(plot.canvas, plot.x - 6 - width, y + face.ascent // 2 - 1, text, MUTED)


def _x_labels(plot: Plot, labels: list[tuple[datetime, str]], start: datetime, end: datetime) -> None:
    face = faces()["tick"]
    baseline = plot.y + plot.h + 6 + face.ascent
    occupied: list[tuple[int, int]] = []
    for when, text in labels:
        x = plot.x_px(when, start, end)
        width = face.width(text)
        left = x - width // 2
        left = max(2, min(left, plot.canvas.w - width - 2))
        if any(not (left + width < begin or left > stop) for begin, stop in occupied):
            continue
        plot.x_tick(x)
        face.draw(plot.canvas, left, baseline, text, MUTED)
        occupied.append((left, left + width + 4))


def _series(rows: list, key: str) -> list[tuple[datetime, float]]:
    points = []
    for row in rows or []:
        if not isinstance(row, dict) or row.get(key) is None:
            continue
        when = _when(row.get("t"))
        try:
            value = float(row[key])
        except (TypeError, ValueError):
            continue
        if when is None:
            continue
        points.append((when, value))
    points.sort(key=lambda item: item[0])
    return points


def _when(stamp) -> datetime | None:
    if not stamp:
        return None
    text = str(stamp).replace("Z", "")[:19]
    try:
        return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _field(space: dict, key: str):
    field = (space or {}).get(key)
    if isinstance(field, dict):
        return field.get("value")
    return None


def _num(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _span(points: list[tuple[datetime, float]]) -> tuple[datetime, datetime]:
    if not points:
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        return now - timedelta(hours=3), now
    if len(points) == 1 or points[-1][0] <= points[0][0]:
        return points[0][0], points[0][0] + timedelta(hours=3 * max(1, len(points)))
    return points[0][0], points[-1][0]


def _spread(points: list[tuple[datetime, float]]) -> list[tuple[datetime, float]]:
    if len(points) >= 2 and points[-1][0] > points[0][0]:
        return points
    start, _end = _span(points)
    return [(start + timedelta(hours=3 * index), value) for index, (_when, value) in enumerate(points)]


def _day_ticks(start: datetime, end: datetime, every: int = 1) -> list[tuple[datetime, str]]:
    if end < start:
        start, end = end, start
    day = datetime(start.year, start.month, start.day, tzinfo=timezone.utc)
    if day < start:
        day += timedelta(days=1)
    ticks = []
    while day <= end:
        ticks.append(day)
        day += timedelta(days=max(1, every))
    if not ticks:
        ticks = [start]
    elif start.date() not in {item.date() for item in ticks} and (ticks[0] - start).total_seconds() > 18 * 3600:
        ticks.insert(0, start)
    if len(ticks) > 6:
        step = max(1, len(ticks) // 5)
        ticks = ticks[::step]
    return [(item, f"{item.day} {MONTHS[item.month - 1]}") for item in ticks]


def _hour_ticks(start: datetime, end: datetime) -> list[tuple[datetime, str]]:
    span = max(0.0, (end - start).total_seconds())
    step = 6
    if span < 6 * 3600:
        step = 1 if span < 3 * 3600 else 3
    cursor = start.replace(minute=0, second=0, microsecond=0)
    if cursor < start:
        cursor += timedelta(hours=1)
    while cursor.hour % step != 0:
        cursor += timedelta(hours=1)
    ticks = []
    while cursor <= end:
        ticks.append((cursor, cursor.strftime("%H:%MZ")))
        cursor += timedelta(hours=step)
    if not ticks:
        ticks = [(start, start.strftime("%H:%MZ"))]
        if end.date() != start.date() or end.hour != start.hour:
            ticks.append((end, end.strftime("%H:%MZ")))
    return ticks


def _step_ticks(lo: float, hi: float, step: float) -> list[tuple[float, str]]:
    if hi <= lo:
        hi = lo + step
    start = math.ceil((lo - 1e-9) / step) * step
    ticks = []
    value = start
    while value <= hi + step * 0.01 and len(ticks) < 8:
        ticks.append((value, f"{value:.0f}"))
        value += step
    if not ticks:
        ticks = [(lo, f"{lo:.0f}"), (hi, f"{hi:.0f}")]
    return ticks


def _line(plot: Plot, points: list[tuple[datetime, float]], color: tuple[int, int, int], start: datetime, end: datetime, lo: float, hi: float, log: bool = False) -> list[tuple[int, int]]:
    mapped = [(plot.x_px(when, start, end), plot.y_px(value, lo, hi, log)) for when, value in points]
    for (x0, y0), (x1, y1) in zip(mapped, mapped[1:]):
        plot.canvas.line(x0, y0, x1, y1, color)
        plot.canvas.line(x0, y0 + 1, x1, y1 + 1, color)
    if len(mapped) == 1:
        x, y = mapped[0]
        plot.fill(x - 2, y - 2, x + 3, y + 3, color)
    return mapped


def _fill_under(plot: Plot, mapped: list[tuple[int, int]], y_base: int, color: tuple[int, int, int]) -> None:
    for index in range(len(mapped) - 1):
        x0, y0 = mapped[index]
        x1, y1 = mapped[index + 1]
        steps = max(1, abs(x1 - x0))
        for step in range(steps + 1):
            x = x0 + (x1 - x0) * step // steps
            y = y0 + (y1 - y0) * step // steps
            top, bot = (y, y_base) if y < y_base else (y_base, y)
            plot.fill(x, top, x + 1, bot, color)
    if len(mapped) == 1:
        x, y = mapped[0]
        top, bot = (y, y_base) if y < y_base else (y_base, y)
        plot.fill(x, top, x + 1, bot, color)


def _bars(plot: Plot, points: list[tuple[datetime, float]], start: datetime, end: datetime, lo: float, hi: float, color_of) -> None:
    if not points:
        return
    xs = [plot.x_px(when, start, end) for when, _value in points]
    gaps = [xs[index + 1] - xs[index] for index in range(len(xs) - 1)]
    typical = max(2, int(sum(gaps) / len(gaps))) if gaps else max(4, plot.w // max(1, len(points)))
    y0 = plot.y_px(lo, lo, hi)
    for index, ((_when, value), x) in enumerate(zip(points, xs)):
        width = max(2, int((gaps[index] if index < len(gaps) else typical) * 0.72))
        y = plot.y_px(value, lo, hi)
        plot.fill(x, y, x + width, y0, color_of(value))


def _note(plot: Plot, text: str) -> None:
    face = faces()["tick"]
    width = face.width(text)
    face.draw(plot.canvas, plot.x + max(4, (plot.w - width) // 2), plot.y + plot.h // 2, text, MUTED)


def _kp_color(value: float) -> tuple[int, int, int]:
    if value < 4:
        return GREEN
    if value < 5:
        return YELLOW
    if value < 6:
        return ORANGE
    return RED


def _plot_box(canvas: Canvas, right: int = 28) -> Plot:
    return Plot(canvas, 44, 34, canvas.w - 44 - right, canvas.h - 34 - 28)


def render_kp(space: dict) -> bytes:
    points = _spread(_series((space.get("series") or {}).get("kp"), "v"))
    value = _num(_field(space, "kp"))
    if value is None and points:
        value = points[-1][1]
    readout = "" if value is None else f"now  {value:.1f}"
    color = MUTED if value is None else _kp_color(value)
    canvas = Canvas(400, 340)
    _header(canvas, "PLANETARY Kp  ·  3 DAY", [(readout, color)])
    plot = _plot_box(canvas, 28)
    lo, hi = 0.0, 9.0
    bands = ((5, 6, GREEN, "G1"), (6, 7, YELLOW, "G2"), (7, 8, ORANGE, "G3"), (8, 9, RED, "G4"))
    for start, end, tone, _label in bands:
        plot.fill(plot.x, plot.y_px(end, lo, hi), plot.x + plot.w, plot.y_px(start, lo, hi), shade(tone, 0.22))
    labels = [(tick, str(tick)) for tick in (0, 3, 5, 7, 9)]
    _y_labels(plot, labels, lo, hi)
    plot.dashed(plot.y_px(5, lo, hi), YELLOW)
    start, end = _span(points)
    if points:
        _bars(plot, points, start, end, lo, hi, _kp_color)
        _x_labels(plot, _day_ticks(start, end, 1), start, end)
    else:
        _note(plot, "no data")
    plot.spine()
    face = faces()["tick"]
    for start, end, tone, label in bands:
        y = (plot.y_px(start, lo, hi) + plot.y_px(end, lo, hi)) // 2
        face.draw(canvas, plot.x + plot.w + 6, y + face.ascent // 2, label, tone)
    face.draw(canvas, plot.x + plot.w + 6, plot.y_px(9, lo, hi) + 2, "G5", RED)
    return canvas.png()


def render_xray(space: dict) -> bytes:
    points = _series((space.get("series") or {}).get("xray"), "v")
    readout = _field(space, "xray")
    text = "" if readout in (None, "") else f"now  {readout}"
    canvas = Canvas(400, 340)
    _header(canvas, "GOES X-RAY  ·  24h", [(text, ORANGE)])
    plot = _plot_box(canvas, 22)
    lo, hi = 1e-9, 1e-3
    bands = (
        (1e-8, 1e-7, GREEN, "A"),
        (1e-7, 1e-6, GREEN, "B"),
        (1e-6, 1e-5, YELLOW, "C"),
        (1e-5, 1e-4, ORANGE, "M"),
        (1e-4, 1e-3, RED, "X"),
    )
    for start, end, tone, _label in bands:
        plot.fill(plot.x, plot.y_px(end, lo, hi, True), plot.x + plot.w, plot.y_px(start, lo, hi, True), shade(tone, 0.20))
    labels = [(10**exp, f"1e{exp}") for exp in range(-8, -3)]
    _y_labels(plot, labels, lo, hi, log=True)
    if points:
        start, end = _span(points)
        _line(plot, points, ORANGE, start, end, lo, hi, log=True)
        _x_labels(plot, _hour_ticks(start, end), start, end)
    else:
        _note(plot, "no data")
    plot.spine()
    face = faces()["tick"]
    for start, end, tone, label in bands:
        mid = math.sqrt(start * end)
        y = plot.y_px(mid, lo, hi, True)
        face.draw(canvas, plot.x + plot.w + 6, y + 2, label, tone)
    return canvas.png()


def render_sfi(space: dict) -> bytes:
    points = _series((space.get("series") or {}).get("sfi"), "v")
    value = _num(_field(space, "sfi"))
    if value is None and points:
        value = points[-1][1]
    readout = "" if value is None else f"{value:.0f} sfu"
    canvas = Canvas(400, 340)
    _header(canvas, "SOLAR FLUX  10.7 cm  ·  30d", [(readout, CYAN)])
    plot = _plot_box(canvas, 12)
    if points:
        values = [item[1] for item in points]
        pad = max(8.0, (max(values) - min(values)) * 0.18)
        lo, hi = min(values) - pad, max(values) + pad
        step = 10.0 if hi - lo > 30 else 5.0
        start, end = _span(points)
        every = 7 if (end - start).total_seconds() > 12 * 86400 else 1
        ticks = _day_ticks(start, end, every)
        mapped = [(plot.x_px(when, start, end), plot.y_px(value, lo, hi)) for when, value in points]
        _fill_under(plot, mapped, plot.y_px(lo, lo, hi), shade(CYAN, 0.28))
        _y_labels(plot, _step_ticks(lo, hi, step), lo, hi)
        for when, _text in ticks:
            plot.vline(plot.x_px(when, start, end), GRID)
        _line(plot, points, CYAN, start, end, lo, hi)
        _x_labels(plot, ticks, start, end)
    else:
        _y_labels(plot, [(60, "60"), (80, "80"), (100, "100")], 60, 120)
        _note(plot, "no data")
    plot.spine()
    return canvas.png()


def render_ssn(space: dict) -> bytes:
    points = _spread(_series((space.get("series") or {}).get("ssn"), "v"))
    value = _num(_field(space, "ssn"))
    if value is None and points:
        value = points[-1][1]
    readout = "" if value is None else f"now  {value:.0f}"
    canvas = Canvas(400, 300)
    _header(canvas, "SUNSPOT NUMBER  ·  30d", [(readout, GOLD)])
    plot = _plot_box(canvas, 12)
    if points:
        peak = max(item[1] for item in points)
        hi = max(10.0, peak * 1.18)
        step = 40.0 if hi > 80 else 20.0 if hi > 40 else 10.0
        _y_labels(plot, _step_ticks(0, hi, step), 0, hi)
        start, end = _span(points)
        _bars(plot, points, start, end, 0, hi, lambda _value: GOLD)
        _line(plot, points, ORANGE, start, end, 0, hi)
        every = 7 if (end - start).total_seconds() > 12 * 86400 else 1
        _x_labels(plot, _day_ticks(start, end, every), start, end)
    else:
        _y_labels(plot, [(0, "0"), (40, "40"), (80, "80")], 0, 80)
        _note(plot, "no data")
    plot.spine()
    return canvas.png()


def _nice_step(lo: float, hi: float) -> float:
    span = max(hi - lo, 1e-6)
    raw = span / 3
    mag = 10 ** math.floor(math.log10(raw))
    for step in (1, 2, 2.5, 5, 10):
        if raw <= step * mag * 1.01:
            return step * mag
    return 10 * mag


def _pane(canvas: Canvas, top: int, height: int, right: int = 10) -> Plot:
    return Plot(canvas, 48, top, canvas.w - 48 - right, height)


def _tag(plot: Plot, text: str, color: tuple[int, int, int]) -> None:
    faces()["tick"].draw(plot.canvas, plot.x + 6, plot.y + faces()["tick"].ascent + 2, text, color)


def render_wind(space: dict) -> bytes:
    series = space.get("series") or {}
    speed = _series(series.get("wind"), "speed")
    density = _series(series.get("wind"), "density")
    bz = _series(series.get("mag"), "bz")
    speed_now = _num(_field(space, "solar_wind"))
    bz_now = _num(_field(space, "bz"))
    if speed_now is None and speed:
        speed_now = speed[-1][1]
    if bz_now is None and bz:
        bz_now = bz[-1][1]
    values = []
    if speed_now is not None:
        values.append((f"{speed_now:.0f} km/s", CYAN))
    if bz_now is not None:
        values.append((f"Bz {bz_now:+.1f} nT", RED if bz_now < 0 else GREEN))
    source = ""
    wind_field = space.get("solar_wind")
    if isinstance(wind_field, dict) and wind_field.get("source"):
        token = str(wind_field["source"]).split()[-1]
        if token.upper() not in {"RTSW", "SWPC", "NOAA"} and len(token) <= 12:
            source = "  " + token
    canvas = Canvas(520, 300)
    _header(canvas, "SOLAR WIND  ·  24h" + source, values)
    times = [item[0] for item in speed + density + bz]
    if times:
        start, end = min(times), max(times)
        if end <= start:
            end = start + timedelta(hours=1)
    else:
        start, end = _span([])
    top = 32
    gap = 6
    height = (canvas.h - top - 26 - gap * 2) // 3
    panes = [
        ("SPEED", speed, CYAN, False),
        ("DENSITY", density, GOLD, False),
        ("Bz GSM", bz, TEXT, True),
    ]
    xlabels = _hour_ticks(start, end)
    for index, (name, points, color, signed) in enumerate(panes):
        plot = _pane(canvas, top + index * (height + gap), height)
        if points:
            vals = [item[1] for item in points]
            if signed:
                lo = min(min(vals), -1.0)
                hi = max(max(vals), 1.0)
                pad = max(0.5, (hi - lo) * 0.15)
                lo, hi = lo - pad, hi + pad
            else:
                lo, hi = min(vals), max(vals)
                pad = max(1.0, (hi - lo) * 0.18) if hi > lo else max(1.0, abs(hi) * 0.2)
                lo, hi = lo - pad, hi + pad
                if name == "DENSITY" and lo < 0:
                    lo = 0
            step = _nice_step(lo, hi)
            if signed:
                _fill_signed(
                    plot,
                    [(plot.x_px(when, start, end), plot.y_px(value, lo, hi)) for when, value in points],
                    plot.y_px(0, lo, hi),
                )
            for when, _text in xlabels:
                plot.vline(plot.x_px(when, start, end), GRID)
            _y_labels(plot, _step_ticks(lo, hi, step), lo, hi)
            if signed:
                plot.hline(plot.y_px(0, lo, hi), ZERO)
            _line(plot, points, color, start, end, lo, hi)
            if index == 2:
                _x_labels(plot, xlabels, start, end)
        else:
            _note(plot, "no data")
        _tag(plot, name, color if name != "Bz GSM" else ACCENT)
        plot.spine()
    return canvas.png()


def _fill_signed(plot: Plot, mapped: list[tuple[int, int]], zero: int) -> None:
    if len(mapped) < 2:
        return
    for index in range(len(mapped) - 1):
        x0, y0 = mapped[index]
        x1, y1 = mapped[index + 1]
        steps = max(1, abs(x1 - x0))
        for step in range(steps + 1):
            x = x0 + (x1 - x0) * step // steps
            y = y0 + (y1 - y0) * step // steps
            if y <= zero:
                plot.fill(x, y, x + 1, zero, shade(GREEN, 0.40))
            else:
                plot.fill(x, zero, x + 1, y, shade(RED, 0.45))


def chart_pngs(space_weather: dict) -> dict[str, bytes]:
    space = space_weather or {}
    return {
        "data/charts/kp.png": render_kp(space),
        "data/charts/xray.png": render_xray(space),
        "data/charts/sfi.png": render_sfi(space),
        "data/charts/ssn.png": render_ssn(space),
        "data/charts/wind.png": render_wind(space),
    }
