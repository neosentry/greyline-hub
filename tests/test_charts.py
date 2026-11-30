import json
import unittest

from greyline_hub.charts import ACCENT, MUTED, chart_pngs, decode_png, encode_png
from greyline_hub.feeds import parse_kp, parse_mag, parse_sfi, parse_ssn, parse_wind, parse_xray


def _near(rgb: bytes, width: int, height: int, color: tuple[int, int, int], tol: int = 36, box=None) -> int:
    x0, y0, x1, y1 = box or (0, 0, width, height)
    found = 0
    for y in range(max(0, y0), min(height, y1)):
        row = y * width * 3
        for x in range(max(0, x0), min(width, x1)):
            i = row + x * 3
            if all(abs(rgb[i + channel] - color[channel]) <= tol for channel in range(3)):
                found += 1
    return found


class ChartTests(unittest.TestCase):
    def test_png_header_and_size(self):
        blob = encode_png(2, 2, bytes([1, 2, 3] * 4))
        self.assertTrue(blob.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn(b"IHDR", blob)
        self.assertEqual(blob[16:24], (2).to_bytes(4, "big") + (2).to_bytes(4, "big"))

    def test_series_parsers_and_dark_charts(self):
        sfi = parse_sfi(
            json.dumps(
                [
                    {"time_tag": "2026-11-01T18:00:00", "flux": 140, "reporting_schedule": "Noon"},
                    {"time_tag": "2026-11-02T18:00:00", "flux": 150, "reporting_schedule": "Afternoon"},
                ]
            )
        )
        self.assertEqual(sfi["value"], 150)
        self.assertEqual(len(sfi["series"]), 2)
        wind = parse_wind(
            json.dumps(
                [
                    {"time_tag": "2026-11-30T00:00:00", "active": False, "proton_speed": 10, "proton_density": 1},
                    {"time_tag": "2026-11-30T00:01:00", "active": True, "proton_speed": 420, "proton_density": 4.2, "source": "DSCOVR"},
                ]
            )
        )
        self.assertEqual(wind["value"], 420)
        self.assertEqual(wind["source"], "DSCOVR")
        self.assertEqual(len(wind["series"]), 1)
        mag = parse_mag(
            json.dumps(
                [{"time_tag": "2026-11-30T00:01:00", "active": True, "bz_gsm": -2.5, "bt": 5, "source": "DSCOVR"}]
            )
        )
        self.assertEqual(mag["bz"], -2.5)
        ssn = parse_ssn(json.dumps([{"Obsdate": "2026-11-01", "swpc_ssn": 110}, {"Obsdate": "2026-11-02", "swpc_ssn": 120}]))
        self.assertEqual(ssn["value"], 120)
        xray = parse_xray(json.dumps([{"time_tag": "2026-11-30T00:00:00Z", "energy": "0.1-0.8nm", "flux": 1.2e-6}]))
        pngs = chart_pngs(
            {
                "series": {
                    "kp": parse_kp(json.dumps([{"time_tag": "2026-11-30T00:00:00", "Kp": 3, "a_running": 1}]))["series"],
                    "xray": xray["series"],
                    "sfi": sfi["series"],
                    "ssn": ssn["series"],
                    "wind": wind["series"],
                }
            }
        )
        self.assertIn("data/charts/kp.png", pngs)
        self.assertTrue(pngs["data/charts/wind.png"].startswith(b"\x89PNG"))
        # The panel background is #0b1220, not white.
        self.assertNotIn(b"\xff\xff\xff\xff\xff\xff", pngs["data/charts/kp.png"][:80])
        for name in ("kp", "xray", "sfi", "ssn", "wind"):
            blob = pngs[f"data/charts/{name}.png"]
            width, height, rgb = decode_png(blob)
            self.assertGreater(width, 100)
            self.assertGreater(_near(rgb, width, height, ACCENT, box=(0, 0, width, 32)), 30)
            self.assertGreater(_near(rgb, width, height, MUTED, box=(0, 24, 52, height - 8)), 12)
