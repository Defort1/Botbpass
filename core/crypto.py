"""AES encryption helpers for meta and stream payloads."""

import json
import random
import time
from Crypto.Cipher import AES
from Crypto.Util import Counter


def generate_stream(ticket: str, screen_width: int = 1920, screen_height: int = 1080) -> str:
    """Generate encrypted mouse/touch event stream."""
    try:
        now = int(time.time() * 1000)
        is_mobile = random.random() < 0.12
        events = []

        def add_event(event_type: int, x: int, y: int, tag: str, t: int):
            events.append({
                "event": event_type,
                "data": {
                    "x": int(max(0, min(screen_width, x))),
                    "y": int(max(0, min(screen_height, y))),
                    "target": tag,
                    "time": int(t),
                },
            })

        btn_x = int(screen_width * 0.50) + random.randint(-70, 70)
        btn_y = int(screen_height * 0.44) + random.randint(-50, 50)

        if is_mobile:
            t = now - random.randint(5000, 14000)
            for _ in range(random.randint(0, 2)):
                t += random.randint(1000, 4000)
                px = random.randint(int(screen_width * 0.15), int(screen_width * 0.85))
                py = random.randint(int(screen_height * 0.15), int(screen_height * 0.75))
                add_event(1, px, py, random.choice(["BUTTON", "A", "DIV"]), t)

            t_click = now - random.randint(120, 600)
            add_event(1, btn_x + random.randint(-5, 5), btn_y + random.randint(-5, 5), "BUTTON", t_click)
            t_touch = t_click - random.randint(40, 140)
            add_event(2, btn_x + random.randint(-8, 8), btn_y + random.randint(-8, 8), "BUTTON", t_touch)
        else:
            cx = random.randint(int(screen_width * 0.10), int(screen_width * 0.90))
            cy = random.randint(int(screen_height * 0.10), int(screen_height * 0.75))
            t = now - random.randint(5000, 14000)

            idle_tags = ["BODY", "DIV", "P", "H1", "H2", "SPAN"]
            approach_tags = ["DIV", "SPAN", "BUTTON"]

            for _ in range(random.randint(2, 5)):
                t += random.randint(180, 1400)
                cx += random.randint(-280, 280)
                cy += random.randint(-180, 180)
                add_event(0, cx, cy, random.choice(idle_tags), t)

            n_app = random.randint(2, 4)
            for i in range(n_app):
                t += random.randint(50, 320)
                frac = (i + 1) / n_app * random.uniform(0.65, 1.0)
                cx = cx + (btn_x - cx) * frac + random.randint(-6, 6)
                cy = cy + (btn_y - cy) * frac + random.randint(-6, 6)
                tag = "BUTTON" if i == n_app - 1 else random.choice(approach_tags)
                add_event(0, cx, cy, tag, t)

            t_prior = now - random.randint(6000, 14000)
            for _ in range(random.randint(0, 3)):
                t_prior += random.randint(600, 2800)
                px = random.randint(int(screen_width * 0.20), int(screen_width * 0.80))
                py = random.randint(int(screen_height * 0.20), int(screen_height * 0.70))
                add_event(1, px, py, random.choice(["BUTTON", "A", "DIV", "SPAN"]), t_prior)

            t += random.randint(140, 700)
            t_click = t
            add_event(1, btn_x + random.randint(-3, 3), btn_y + random.randint(-3, 3), "BUTTON", t_click)
            t_move = t_click - random.randint(14, 55)
            add_event(0, btn_x + random.randint(-6, 6), btn_y + random.randint(-6, 6), "BUTTON", t_move)

        events.append({"event": 5, "data": {"time": now, "length": 0}})
        payload = json.dumps({"events": events})

        key = bytes(ord(c) for c in ticket[1:17])
        iv_bytes = bytes(ord(c) for c in ticket[17:33])
        ctr = Counter.new(128, initial_value=int.from_bytes(iv_bytes, "big"))
        cipher = AES.new(key, AES.MODE_CTR, counter=ctr)
        return cipher.encrypt(payload.encode("utf-8")).hex()
    except Exception:
        return ""


def get_meta(ticket: str, screen_res: str, user_agent: str, nav_platform: str) -> str:
    """Generate encrypted browser metadata."""
    try:
        if not ticket or len(ticket) < 32:
            return "empty"

        key = bytes(ord(c) for c in ticket[0:16])
        iv_bytes = bytes(ord(c) for c in ticket[16:32])
        sw, sh = map(int, screen_res.split("x"))
        avail_h = sh - random.choices([40, 48, 32, 23], weights=[55, 20, 15, 10])[0]

        plugins = [
            {"name": "PDF Viewer", "filename": "internal-pdf-viewer", "description": "Portable Document Format"},
            {"name": "Chrome PDF Viewer", "filename": "internal-pdf-viewer", "description": "Portable Document Format"},
            {"name": "Chromium PDF Viewer", "filename": "internal-pdf-viewer", "description": "Portable Document Format"},
            {"name": "Microsoft Edge PDF Viewer", "filename": "internal-pdf-viewer", "description": "Portable Document Format"},
            {"name": "WebKit built-in PDF", "filename": "internal-pdf-viewer", "description": "Portable Document Format"},
        ]
        mimetypes = [
            {"type": "application/pdf", "description": "Portable Document Format", "suffixes": "pdf"},
            {"type": "text/pdf", "description": "Portable Document Format", "suffixes": "pdf"},
        ]

        conn = random.choices(
            [
                {"effectiveType": "4g", "downlink": 10, "rtt": 50},
                {"effectiveType": "4g", "downlink": 5, "rtt": 75},
                {"effectiveType": "4g", "downlink": 2.5, "rtt": 100},
                {"effectiveType": "4g", "downlink": 1.25, "rtt": 150},
                {"effectiveType": "3g", "downlink": 0.75, "rtt": 300},
                {"effectiveType": "3g", "downlink": 0.5, "rtt": 375},
            ],
            weights=[40, 22, 16, 10, 8, 4],
        )[0]

        hist_len = random.choices([1, 2, 3, 4], weights=[30, 35, 25, 10])[0]

        info = [
            {
                "name": "screen",
                "data": {
                    "width": sw,
                    "height": sh,
                    "availWidth": sw,
                    "availHeight": avail_h,
                    "colorDepth": 24,
                    "pixelDepth": 24,
                    "orientation": {"type": "landscape-primary", "angle": 0},
                },
            },
            {
                "name": "navigator",
                "data": {
                    "userAgent": user_agent,
                    "platform": nav_platform,
                    "maxTouchPoints": 0,
                    "plugins": {"length": len(plugins), "item": plugins},
                    "mimeTypes": {"length": len(mimetypes), "item": mimetypes},
                },
            },
            {"name": "performance", "data": int(time.time() * 1000)},
            {"name": "history", "data": {"length": hist_len}},
            {"name": "webdriver", "webdriver": False},
            {"name": "connection", "data": {**conn, "saveData": False}},
        ]

        payload = json.dumps({"browserInfo": info}, separators=(",", ":"))
        ctr = Counter.new(128, initial_value=int.from_bytes(iv_bytes, "big"))
        cipher = AES.new(key, AES.MODE_CTR, counter=ctr)
        return cipher.encrypt(payload.encode("utf-8")).hex()
    except Exception:
        return "empty"
