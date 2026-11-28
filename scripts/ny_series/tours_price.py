#!/usr/bin/env python3
"""Live package-tour prices (hotel + flight) from the Travelata partners API.

Дополняет отели: показывает готовый тур «отель + перелёт» на двоих, если он есть
на нужные даты. Официальный партнёрский API (Basic auth, Travelpayouts campaign 18),
поэтому данные живые и с прямой ссылкой на страницу тура.

Правила:
  * нет туров — честно возвращаем None, ничего не выдумываем;
  * ошибки API — TourPriceError с причиной и записью в tours_price.log;
  * кеш 30 минут в tours_cache.json, чтобы не дёргать API на каждый пост.

CLI:  python3 tours_price.py [Город ...]
"""
from __future__ import annotations

import base64
import datetime
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "tours_price.log")
CACHE = os.path.join(BASE, "tours_cache.json")
ENV_PATH = "/Users/vd/Documents/deepseek-harness/default-workspace/content-factory/.env"
# launchd-агенты не имеют доступа к ~/Documents (TCC), поэтому локальная копия кредов
LOCAL_ENV = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env.local")

API = "https://api-gateway.travelata.ru"
RUSSIA = 76
MOSCOW = 2
ADULTS = 2
CHECKIN_FROM = "2026-12-30"
CHECKIN_TO = "2027-01-03"
NIGHTS_FROM, NIGHTS_TO = 3, 5
CACHE_TTL = 1800

# город поста -> курорты Travelata (id из /partners/directory/resorts)
RESORTS = {
    "Великий Устюг": [1589],
    "Казань": [1650],
    "Санкт-Петербург": [1817],
    "Сочи": [1545, 1620, 1704, 1843],
    "Мурманск": [1726],
    "Калининград": [1651],
    "Байкал": [1757],
}


class TourPriceError(RuntimeError):
    """Туры недоступны; причина в тексте."""


def log(msg: str) -> None:
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def _read_env_file(path):
    out = {}
    try:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return out


def _creds():
    login = os.environ.get("TRAVELATA_LOGIN", "").strip()
    password = os.environ.get("TRAVELATA_PASSWORD", "").strip()
    if not (login and password):
        local = _read_env_file(LOCAL_ENV)
        login = login or local.get("TRAVELATA_LOGIN", "")
        password = password or local.get("TRAVELATA_PASSWORD", "")
    if not (login and password):
        try:
            for line in open(ENV_PATH, encoding="utf-8"):
                line = line.strip()
                if line.startswith("TRAVELATA_LOGIN="):
                    login = line.split("=", 1)[1].strip().strip('"')
                elif line.startswith("TRAVELATA_PASSWORD="):
                    password = line.split("=", 1)[1].strip().strip('"')
        except Exception:
            pass
    if not (login and password):
        raise TourPriceError("нет TRAVELATA_LOGIN/TRAVELATA_PASSWORD")
    return login, password


def _get(path: str, params: dict) -> dict:
    login, password = _creds()
    auth = base64.b64encode(("%s:%s" % (login, password)).encode()).decode()
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={
        "Authorization": "Basic " + auth,
        "User-Agent": "goodtravel-ny/1.0",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise TourPriceError("HTTP %s на %s" % (e.code, path))
    except Exception as e:
        raise TourPriceError("%s: %s" % (type(e).__name__, str(e)[:120]))
    if not data.get("success"):
        raise TourPriceError("API success=false на %s" % path)
    return data.get("result") or {}


def _cached():
    try:
        d = json.load(open(CACHE))
        if time.time() - d.get("ts", 0) < CACHE_TTL:
            return d.get("tours", {})
    except Exception:
        pass
    return {}


def _save_cache(tours):
    try:
        json.dump({"ts": time.time(), "tours": tours}, open(CACHE, "w"), ensure_ascii=False)
    except Exception:
        pass


def best_tour(city: str, use_cache: bool = True):
    """Самый дешёвый тур на двоих для города или None. Бросает TourPriceError при сбое API."""
    cache = _cached() if use_cache else {}
    if city in cache:
        return cache[city]

    ids = RESORTS.get(city)
    if not ids:
        raise TourPriceError("город %r не сопоставлен с курортами Travelata" % city)

    rows = _get("/partners/statistic/cheapestTours", {
        "countries[]": [RUSSIA],
        "departureCity": MOSCOW,
        "touristGroup[adults]": ADULTS,
        "touristGroup[kids]": 0,
        "checkInDateRange[from]": CHECKIN_FROM,
        "checkInDateRange[to]": CHECKIN_TO,
        "nightRange[from]": NIGHTS_FROM,
        "nightRange[to]": NIGHTS_TO,
        "resorts[]": ids,
    })
    if isinstance(rows, dict):
        rows = rows.get("tours") or []
    if not rows:
        log("none city=%s" % city)
        cache[city] = None
        _save_cache(cache)
        return None
    best = min(rows, key=lambda t: float(t.get("price") or 0))
    # tourPageUrl содержит identity, который живёт ~30 минут — в канале он протухнет.
    # Поэтому ссылаемся на постоянную карточку отеля, а identity держим запасным вариантом.
    hotel_id = best.get("hotelId")
    url = ("https://travelata.ru/hotel/%s" % hotel_id) if hotel_id else (best.get("tourPageUrl") or "")
    out = {
        "city": city,
        "provider": "travelata",
        "price": int(float(best.get("price") or 0)),
        "nights": int(best.get("nights") or 0),
        "hotel": best.get("hotelName") or "",
        "checkin": best.get("checkinDate") or "",
        "url": url,
        "tour_url": best.get("tourPageUrl") or "",
        "tours": len(rows),
    }
    log("OK city=%s price=%s nights=%s" % (city, out["price"], out["nights"]))
    cache[city] = out
    _save_cache(cache)
    return out


if __name__ == "__main__":
    import sys
    names = sys.argv[1:] or list(RESORTS)
    for c in names:
        try:
            print(c, "->", best_tour(c, use_cache=False))
        except TourPriceError as e:
            print(c, "-> FAIL:", e)
