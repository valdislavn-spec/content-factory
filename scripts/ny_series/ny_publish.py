#!/usr/bin/env python3
"""Daily New Year travel series publisher for TG channel «Путешествия | GOODTRAVEL007»."""
import argparse, datetime, importlib.util, json, os, shutil, subprocess, sys, urllib.parse, urllib.request

BASE = os.environ.get("NY_BASE") or os.path.dirname(os.path.abspath(__file__))
POSTS = os.path.join(BASE, "ny_posts.json")
LOG = os.path.join(BASE, "ny_publish.log")
STATE = os.path.join(BASE, "ny_state.json")
ENV_PATH = os.environ.get("NY_ENV_FILE", "")
START = datetime.date(2026, 11, 28)

def load_env():
    env = dict(os.environ)
    if not ENV_PATH:
        return env
    try:
        for line in open(ENV_PATH):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return env

ENV = load_env()
TOKEN = ENV.get("TRAVELPAYOUTS_TOKEN", "")
MARKER = ENV.get("TRAVELPAYOUTS_MARKER", "674170")

def log(msg):
    with open(LOG, "a") as f:
        f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")

def notify(msg):
    try:
        subprocess.run(["osascript", "-e",
                        "display notification %s with title %s" % (json.dumps(msg), json.dumps("NY-посты"))],
                       timeout=10, capture_output=True)
    except Exception:
        pass

def state():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}

def save_state(d):
    json.dump(d, open(STATE, "w"), ensure_ascii=False, indent=1)

def matrix(origin, dest, month, days):
    q = urllib.parse.urlencode({"origin": origin, "destination": dest, "month": month,
                                "currency": "rub", "show_to_affiliates": "true",
                                "token": TOKEN, "limit": "60"})
    try:
        with urllib.request.urlopen("https://api.travelpayouts.com/v2/prices/month-matrix?" + q, timeout=45) as r:
            d = json.loads(r.read().decode())
    except Exception as e:
        log("price error %s->%s: %s" % (origin, dest, e))
        return {}
    out = {}
    for row in d.get("data") or []:
        dd = (row.get("depart_date") or "")[:10]
        if dd[8:10] in days and row.get("value"):
            v = int(row["value"])
            if dd not in out or v < out[dd]:
                out[dd] = v
    return out

def price(idea):
    o = matrix("MOW", idea["iata"], "2026-12", {"26","27","28","29","30","31"})
    if not o:
        return None
    od = min(o, key=lambda d: o[d])
    return {"out": od, "out_price": o[od], "back": "2027-01-05"}

def fmt_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%d.%m")

def link(idea, p):
    od = datetime.date.fromisoformat(p["out"]).strftime("%d%m")
    bd = datetime.date.fromisoformat(p["back"]).strftime("%d%m")
    return "https://www.aviasales.ru/search/MOW%s%s%s1?marker=%s" % (od, idea["iata"], bd, MARKER)

def nights_word(n):
    n = int(n or 0)
    if n % 10 == 1 and n % 100 != 11:
        return "%d ночь" % n
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return "%d ночи" % n
    return "%d ночей" % n

def build(idea, p, today, hp=None, tp=None):
    lines = ["<b>%s</b>" % idea["title"], "", idea["lead"], "", "<b>Что делать:</b>"]
    for i, b in enumerate(idea["bullets"], 1):
        lines.append("%d) %s" % (i, b))
    lines.append("")
    if p:
        lines.append("✈️ Москва → %s: <b>от %s ₽</b> в одну сторону (вылет %s)" % (
            idea["airport"], "{:,}".format(p["out_price"]).replace(",", " "), fmt_date(p["out"])))
        if hp:
            lines.append("🏨 Отели: <b>от %s ₽/ночь</b> (Ostrovok, 30.12–03.01, 2 гостя)" % "{:,}".format(hp["from_per_night"]).replace(",", " "))
        slug = (hp or {}).get("slug") or ""
        if slug:
            lines.append('🏨 Жильё: <a href="https://ostrovok.ru/hotel/russia/%s/?dates=30.12.2026-03.01.2027&guests=2&marker=%s">ссылка</a>' % (slug, MARKER))
        else:
            lines.append('🏨 Жильё: <a href="https://ostrovok.ru/hotels/russia/?dates=30.12.2026-03.01.2027&guests=2&marker=%s">ссылка</a>' % MARKER)
        if tp:
            lines.append('🎒 Тур «отель + перелёт»: <b>от %s ₽</b> на двоих, %s — <a href="%s">ссылка</a>' % (
                "{:,}".format(tp["price"]).replace(",", " "), nights_word(tp["nights"]), tp["url"]))
        lines.append('🔗 Билеты туда-обратно (05.01): <a href="%s">ссылка</a>' % link(idea, p))
        lines.append("")
        sources = "билеты — Aviasales"
        if hp:
            sources += ", отели — Ostrovok"
        if tp:
            sources += ", туры — Travelata"
        lines.append("<i>Цены проверены %s: %s. Цены меняются — финальные смотрите по ссылкам.</i>" % (today.strftime("%d.%m.%Y"), sources))
    else:
        lines.append('✈️ Актуальные цены на билеты: <a href="https://www.aviasales.ru/?marker=%s">ссылка</a>' % MARKER)
    lines.append("")
    lines.append(idea["hashtags"])
    return "\n".join(lines)

def tg():
    spec = importlib.util.spec_from_file_location("tg", os.path.join(BASE, "tg_mcp.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--idea", type=int)
    ap.add_argument("--catch-up", action="store_true", help="publish today's post if 10:00 passed and it was missed")
    args = ap.parse_args()

    today = datetime.date.today()
    if args.catch_up and datetime.datetime.now().hour < 10:
        print("before 10:00 — skip")
        return
    posts = json.load(open(POSTS))
    if args.idea:
        idea = next(p for p in posts if p["id"] == args.idea)
    else:
        idx = (today - START).days % len(posts)
        idea = posts[idx]

    st = state()
    if st.get("last_date") == today.isoformat() and not args.force and not args.dry_run:
        print("already published today:", st)
        return

    p = price(idea)
    hp = None
    try:
        import hotel_price
        hp = hotel_price.night_price(idea["city"])
    except Exception as e:
        # живые цены недоступны — публикуем без цифры по отелям, а не с выдуманной
        log("hotel price unavailable for %s: %s" % (idea["city"], e))
    tp = None
    try:
        import tours_price
        tp = tours_price.best_tour(idea["city"])
    except Exception as e:
        log("tour price unavailable for %s: %s" % (idea["city"], e))
    text = build(idea, p, today, hp, tp)
    if args.dry_run:
        print(text)
        return

    m = tg()
    r = {}
    for attempt in range(3):
        r = m.api("sendMessage", {"chat_id": m.CHANNELS["travel"], "text": text,
                                  "parse_mode": "HTML", "disable_web_page_preview": "false"})
        if r.get("ok"):
            break
        log("send attempt %d failed: %s" % (attempt + 1, str(r.get("description"))[:200]))
        if attempt < 2:
            import time as _t
            _t.sleep(30)
    if not r.get("ok"):
        notify("Не удалось опубликовать пост: %s" % str(r.get("description"))[:120])
    if r.get("ok"):
        mid = r["result"]["message_id"]
        log("posted idea %s (%s) msg %s price %s hotel %s tour %s" % (
            idea["id"], idea["city"], mid, p["out_price"] if p else "-",
            hp["from_per_night"] if hp else "-", tp["price"] if tp else "-"))
        save_state({"last_date": today.isoformat(), "last_idea": idea["id"], "message_id": mid})
        print("posted", idea["id"], idea["city"], "msg", mid)
    else:
        log("post failed idea %s: %s" % (idea["id"], str(r.get("description"))[:200]))
        print("FAILED", r.get("description"))
        sys.exit(1)

if __name__ == "__main__":
    main()
