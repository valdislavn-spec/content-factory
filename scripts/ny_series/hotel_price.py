#!/usr/bin/env python3
"""Live hotel prices (per night) for the New Year series.

Provider chain (first configured one wins):
  1. "ostrovok_b2b"  - official Ostrovok B2B API. Needs OSTROVOK_B2B_LOGIN /
     OSTROVOK_B2B_PASSWORD and a partner contract (docs-api.ostrovok.ru).
     Not implemented until credentials exist: raises a clear error.
  2. "ostrovok_serp" - live prices from the public Ostrovok site API.
     Unofficial and brittle (depends on page internals), therefore every
     failure raises HotelPriceError with a reason instead of returning None.

Rules:
  * никогда не возвращаем выдуманную цену: либо живые данные, либо исключение;
  * каждый вызов пишется в hotel_price.log;
  * окно дат фиксированное: 30.12.2026 - 03.01.2027, 2 взрослых.

CLI:
    python3 hotel_price.py                 # все города
    python3 hotel_price.py Казань Сочи     # выбранные
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "hotel_price.log")

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36")

SLUGS = {
    "Великий Устюг": "velikiy_ustyug",
    "Казань": "kazan",
    "Санкт-Петербург": "st._petersburg",
    "Сочи": "sochi",
    "Мурманск": "murmansk",
    "Калининград": "kaliningrad",
    "Байкал": "irkutsk",
}

CHECKIN = "2026-12-30"
CHECKOUT = "2027-01-03"
PROVIDER = os.environ.get("HOTEL_PROVIDER", "").strip()


class HotelPriceError(RuntimeError):
    """Live hotel price is unavailable; carries a human-readable reason."""


def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def _curl(url: str, extra=None, data=None, timeout: int = 45) -> str:
    cmd = ["curl", "-sSL", "-m", str(timeout), "-A", UA]
    if data is not None:
        cmd += ["-H", "content-type: application/json", "-H", "accept: application/json"]
        cmd += ["--data-binary", data]
    if extra:
        cmd += extra
    cmd.append(url)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise HotelPriceError("curl exit %s: %s" % (proc.returncode, (proc.stderr or "")[:120]))
    return proc.stdout


def _ostrovok_b2b(city: str):
    login = os.environ.get("OSTROVOK_B2B_LOGIN", "").strip()
    password = os.environ.get("OSTROVOK_B2B_PASSWORD", "").strip()
    if not (login and password):
        raise HotelPriceError(
            "провайдер ostrovok_b2b выбран, но OSTROVOK_B2B_LOGIN/OSTROVOK_B2B_PASSWORD не заданы")
    raise HotelPriceError(
        "официальный клиент Ostrovok B2B ещё не реализован: нужен контракт и доступ к "
        "docs-api.ostrovok.ru (выдаётся партнёру), затем этот провайдер включается")


def _ostrovok_serp(city: str):
    slug = SLUGS.get(city)
    if not slug:
        raise HotelPriceError("город %r не в списке SLUGS" % city)
    dates = "%s-%s" % (CHECKIN[8:10] + "." + CHECKIN[5:7] + "." + CHECKIN[:4],
                       CHECKOUT[8:10] + "." + CHECKOUT[5:7] + "." + CHECKOUT[:4])
    page = "https://ostrovok.ru/hotel/russia/%s/?dates=%s&guests=2" % (slug, dates)

    last_err = "unknown"
    for attempt in range(3):
        if attempt:
            time.sleep(2 * attempt)
        html = _curl(page)
        m = re.search(r'"searchUuid"\s*:\s*"([^"]+)"', html)
        r = re.search(r'"regionId"\s*:\s*(\d+)', html)
        if not m or not r:
            last_err = "в ответе страницы нет searchUuid/regionId (вёрстка изменилась?)"
            continue
        sid, region = m.group(1), int(r.group(1))
        body = {"session_params": {"arrival_date": CHECKIN, "currency": "RUB",
                                   "departure_date": CHECKOUT, "language": "ru",
                                   "paxes": [{"adults": 2}], "region_id": region,
                                   "search_uuid": sid},
                "page": 1, "filters": {}, "session_id": sid, "map_hotels": True}
        raw = _curl("https://ostrovok.ru/hotel/search/v2/site/serp?session=" + sid,
                    extra=["-H", "referer: " + page], data=json.dumps(body))
        try:
            d = json.loads(raw)
        except Exception:
            last_err = "SERP вернул не JSON (%s...)" % raw[:60].replace("\n", " ")
            continue
        prices = []
        for h in d.get("hotels") or []:
            for rate in h.get("rates") or []:
                for pt in (rate.get("payment_options") or {}).get("payment_types") or []:
                    try:
                        v = float(pt.get("average_show_price_per_day") or 0)
                    except Exception:
                        v = 0
                    if v >= 500:
                        prices.append(v)
        if not prices:
            last_err = "SERP не вернул ни одной цены"
            continue
        prices.sort()
        idx = max(0, int(len(prices) * 0.1))  # 10-й перцентиль, чтобы не ловить хостелы
        return {"city": city, "provider": "ostrovok_serp", "slug": slug,
                "from_per_night": int(prices[idx]), "min": int(prices[0]),
                "count": len(prices), "checkin": CHECKIN, "checkout": CHECKOUT}

    raise HotelPriceError("%s: %s" % (city, last_err))


def night_price(city: str) -> dict:
    """Live per-night hotel price or HotelPriceError. Never returns a made-up value."""
    provider = PROVIDER or ("ostrovok_b2b" if os.environ.get("OSTROVOK_B2B_LOGIN") else "ostrovok_serp")
    try:
        data = _ostrovok_b2b(city) if provider == "ostrovok_b2b" else _ostrovok_serp(city)
    except HotelPriceError as e:
        log("FAIL provider=%s city=%s: %s" % (provider, city, e))
        raise
    log("OK provider=%s city=%s price=%s count=%s" % (provider, city,
                                                      data["from_per_night"], data["count"]))
    return data


def check(cities=None):
    """Health check: dict city -> price|error. Used by hotel_health.py."""
    out = {}
    for city in (cities or list(SLUGS)):
        try:
            out[city] = {"ok": True, "price": night_price(city)["from_per_night"]}
        except HotelPriceError as e:
            out[city] = {"ok": False, "error": str(e)}
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or list(SLUGS)
    failed = 0
    for city in names:
        try:
            print(city, "->", night_price(city))
        except HotelPriceError as e:
            failed += 1
            print(city, "-> FAIL:", e)
    sys.exit(1 if failed else 0)
