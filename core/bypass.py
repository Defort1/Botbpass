"""Core PlatoRelay key bypass logic."""

from __future__ import annotations

import base64
import json
import random
import re
import time
import traceback
import urllib.parse
from typing import Callable, Optional

from curl_cffi import requests as cffi_requests

from .crypto import generate_stream, get_meta
from .fingerprint import IMPERSONATE_MAP, random_fingerprint

PRIORITY = ["r", "url", "target", "dest", "destination", "redirect", "link", "go", "u", "href"]
URL_PATTERN = re.compile(r"https?://[^\s\"'<>]+")


def _get_param(url: str, param: str) -> Optional[str]:
    if not url:
        return None
    try:
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        values = params.get(param, [])
        return values[0] if values else None
    except Exception:
        return None


def _build_session(fp: dict) -> cffi_requests.Session:
    impersonate = IMPERSONATE_MAP.get(fp["chrome_version"], "chrome120")
    session = cffi_requests.Session(impersonate=impersonate)
    session.headers.update(
        {
            "User-Agent": fp["user_agent"],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": fp["language"],
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Connection": "keep-alive",
            "Sec-CH-UA": fp["sec_ch_ua"],
            "Sec-CH-UA-Mobile": "?0",
            "Sec-CH-UA-Platform": fp["sec_ch_ua_platform"],
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
        }
    )
    return session


def check_key(ticket: str, session: cffi_requests.Session) -> Optional[str]:
    try:
        resp = session.get(f"https://auth.platorelay.com/api/session/status?ticket={ticket}").json()
        key = resp.get("data", {}).get("key")
        if not key or key == "KEY_NOT_FOUND":
            return None
        return key
    except Exception:
        return None


def _resolve_service(pref: Optional[int], meta: dict) -> int:
    if isinstance(pref, int):
        return pref
    service_bits = (meta.get("activeRevenueProfile") or {}).get("service", 0) or 0
    if service_bits & 1:
        return 1
    if service_bits & 2:
        return 2
    if service_bits & 4:
        return 4
    return 1


def _get_metadata(ticket: str, session: cffi_requests.Session) -> Optional[dict]:
    try:
        j = session.get(f"https://auth.platorelay.com/api/session/metadata?ticket={ticket}").json()
        if j.get("success"):
            return j.get("data") or {}
    except Exception:
        pass
    return None


def try_decode(value: str) -> Optional[str]:
    if not value or len(value) < 16:
        return None
    value = value.strip().replace(" ", "+")
    for candidate in (value, urllib.parse.unquote(value)):
        for decoder in (base64.b64decode, base64.urlsafe_b64decode):
            for source in (candidate, candidate + "=" * (-len(candidate) % 4)):
                try:
                    text = decoder(source).decode("utf-8", "ignore")
                except Exception:
                    continue
                if text.startswith("http"):
                    return text
                match = URL_PATTERN.search(text)
                if match:
                    return match.group(0)
    return None


def extract_dynamic(url: str) -> tuple[Optional[str], Optional[str]]:
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    ordered = [key for key in PRIORITY if key in query] + [key for key in query if key not in PRIORITY]
    for key in ordered:
        for value in query[key]:
            decoded = try_decode(value)
            if decoded:
                return decoded, key
    return None, None


def _bypass_loot(loot_url: str) -> Optional[str]:
    try:
        time.sleep(1)
        destination, _ = extract_dynamic(loot_url)
        time.sleep(0.5)
        if destination:
            return destination
    except Exception:
        pass
    return None


def _human_delay() -> None:
    time.sleep(random.uniform(2.2, 2.5))


def get_key(
    url: str,
    verbose_cb: Optional[Callable[[str], None]] = None,
    service: Optional[int] = None,
) -> str:
    """
    Bypass PlatoRelay checkpoints and return the key.

    Args:
        url: The PlatoRelay auth URL containing ticket.
        verbose_cb: Optional callback for progress messages.
        service: Optional forced service id.

    Returns:
        The key string on success, or an error message starting with "bypass fail!".
    """
    start_time = time.time()
    vcb = verbose_cb or (lambda msg: None)

    fp = random_fingerprint()
    session = _build_session(fp)

    session.headers.update(
        {
            "Accept": "application/json",
            "X-Client-Name": "platoboost webclient",
            "X-Client-Version": "5.3.5",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
        }
    )
    session.headers.pop("Sec-Fetch-User", None)
    session.headers.pop("Upgrade-Insecure-Requests", None)

    try:
        ticket = _get_param(url, "d") or _get_param(url, "ticket")
        hash_param = _get_param(url, "hash")
        screen_res = fp["resolution"]
        sw, sh = map(int, screen_res.split("x"))
        user_agent = fp["user_agent"]
        nav_plat = fp["navigator_platform"]

        if not ticket:
            return "bypass fail! (missing ticket)"

        session.headers["Referer"] = f"https://auth.platorelay.com/a?d={ticket}"

        key = check_key(ticket, session)
        if key:
            elapsed = time.time() - start_time
            vcb(f"[+] Done in {elapsed:.2f}s")
            return key

        vcb("Running bypass...")
        resolved = True
        too_fast_retries = 0

        for _ in range(30):
            meta = _get_metadata(ticket, session)
            if meta is None:
                vcb("[!] metadata fetch failed")
                break

            completed = meta.get("completed", 0)
            total = (meta.get("activeRevenueProfile") or {}).get("checkpointCount", 0)
            svc = _resolve_service(service, meta)
            vcb(f"checkpoint {completed}/{total}")

            if completed >= total:
                break

            step_url = f"https://auth.platorelay.com/api/session/step?ticket={ticket}&service={svc}"
            if hash_param:
                step_url += f"&hash={hash_param}"

            payload = {
                "captcha": None,
                "meta": get_meta(ticket, screen_res, user_agent, nav_plat),
                "stream": generate_stream(ticket, sw, sh),
                "resolved": resolved,
            }

            resp_raw = session.put(step_url, json=payload)
            try:
                resp = resp_raw.json()
            except Exception:
                resp = {}

            loot_url = (resp.get("data") or {}).get("url") if resp.get("success") else None

            if not loot_url:
                msg = (resp.get("data") or {}).get("message") or resp.get("message") or ""
                msg_lower = msg.lower()
                if "too fast" in msg_lower or "slow down" in msg_lower:
                    too_fast_retries += 1
                    wait_time = 3 + too_fast_retries * 2
                    vcb(f"[!] too fast detected, waiting {wait_time}s... (retry #{too_fast_retries})")
                    time.sleep(wait_time)
                    continue

                too_fast_retries = 0
                vcb(f"[step] {msg or json.dumps(resp)}")

                key = check_key(ticket, session)
                if key:
                    elapsed = time.time() - start_time
                    vcb(f"[+] Done in {elapsed:.2f}s")
                    return key

                _human_delay()
                continue

            vcb("Bypassing ad link...")
            result = _bypass_loot(loot_url)
            if not result:
                vcb("[!] loot bypass failed, retrying...")
                _human_delay()
                continue

            new_ticket = _get_param(result, "d") or _get_param(result, "ticket")
            if new_ticket:
                ticket = new_ticket
                hash_param = _get_param(result, "hash")
                session.headers["Referer"] = f"https://auth.platorelay.com/a?d={ticket}"

            for visit_url in (loot_url, result):
                try:
                    session.get(visit_url, timeout=6)
                except Exception:
                    pass

            _human_delay()

        meta = _get_metadata(ticket, session) or {}
        completed = meta.get("completed", 0)
        total = (meta.get("activeRevenueProfile") or {}).get("checkpointCount", 0)
        if completed < total:
            vcb(f"Waiting for checkpoints to sync ({completed}/{total})...")
            time.sleep(2)

        vcb("Unlocking...")
        svc = _resolve_service(service, meta)
        step_url = f"https://auth.platorelay.com/api/session/step?ticket={ticket}&service={svc}"
        if hash_param:
            step_url += f"&hash={hash_param}"

        unlock_payload = {
            "captcha": None,
            "meta": get_meta(ticket, screen_res, user_agent, nav_plat),
            "stream": generate_stream(ticket, sw, sh),
            "resolved": resolved,
        }

        unlock_resp = session.put(step_url, json=unlock_payload).json()
        if not unlock_resp.get("success"):
            msg = (unlock_resp.get("data") or {}).get("message") or unlock_resp.get("message") or ""
            vcb(f"[unlock] Attempt 1 failed: {msg}")
            vcb("[unlock] Retrying in 3s...")
            time.sleep(3)
            unlock_payload["stream"] = generate_stream(ticket, sw, sh)
            unlock_payload["meta"] = get_meta(ticket, screen_res, user_agent, nav_plat)
            unlock_resp = session.put(step_url, json=unlock_payload).json()
            if not unlock_resp.get("success"):
                msg = (unlock_resp.get("data") or {}).get("message") or unlock_resp.get("message") or ""
                vcb(f"[unlock] All attempts failed: {msg}")

        vcb("Fetching key...")
        for _ in range(8):
            key = check_key(ticket, session)
            if key:
                elapsed = time.time() - start_time
                vcb(f"[+] Done in {elapsed:.2f}s")
                return key
            time.sleep(1.5)

        elapsed = time.time() - start_time
        return f"bypass fail! ({elapsed:.2f}s)"

    except Exception:
        elapsed = time.time() - start_time
        vcb(f"[!] {traceback.format_exc()}")
        return f"bypass fail! ({elapsed:.2f}s)"
    finally:
        try:
            session.close()
        except Exception:
            pass
