#!/usr/bin/env python3
"""Minimal Telegram MCP server for the GOODTRAVEL007 travel channel."""
import json, os, sys, urllib.parse, urllib.request

ENV_PATH = os.environ.get("TG_ENV_FILE", "")
PROTO = "2025-06-18"

def load_env():
    env = {}
    if not ENV_PATH:
        env = {k: v for k, v in os.environ.items() if k.startswith("TELEGRAM")}
        return env
    try:
        for line in open(ENV_PATH, encoding="utf-8"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env[k] = v
    except Exception:
        pass
    env.update({k: v for k, v in os.environ.items() if k.startswith("TELEGRAM")})
    return env

ENV = load_env()
TOKEN = (ENV.get("TELEGRAM_BOT_TOKEN") or "").strip()
BASE = (ENV.get("TELEGRAM_API_BASE") or "https://api.telegram.org").rstrip("/")
CHANNELS = {
    "travel": (ENV.get("TELEGRAM_CHAT_ID_TRAVEL") or "-1003703998477").strip(),
}
for alias, key in (("culture", "TELEGRAM_CHAT_ID_CULTURE"), ("tech", "TELEGRAM_CHAT_ID_TECH_AI"),
                   ("business", "TELEGRAM_CHAT_ID_BUSINESS_FINANCE"), ("science", "TELEGRAM_CHAT_ID_SCIENCE_HEALTH")):
    if ENV.get(key):
        CHANNELS[alias] = ENV[key].strip()

def api(method, params=None):
    if not TOKEN:
        return {"ok": False, "description": "TELEGRAM_BOT_TOKEN не задан"}
    url = "%s/bot%s/%s" % (BASE, TOKEN, method)
    data = urllib.parse.urlencode({k: v for k, v in (params or {}).items() if v is not None}).encode()
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
               "Accept": "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=40) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"ok": False, "description": str(e)[:300]}

def tool_list():
    return [
        {"name": "tg_channel_info", "description": "Информация о Telegram-канале «Путешествия | GOODTRAVEL007»: id, username, число подписчиков.",
         "inputSchema": {"type": "object", "properties": {"channel": {"type": "string", "default": "travel"}}}},
        {"name": "tg_send_message", "description": "Опубликовать текстовый пост в Telegram-канал «Путешествия | GOODTRAVEL007» (или другой канал из списка).",
         "inputSchema": {"type": "object", "properties": {
            "text": {"type": "string", "description": "Текст поста (HTML разрешён)"},
            "channel": {"type": "string", "default": "travel"},
            "disable_preview": {"type": "boolean", "default": False},
            "dry_run": {"type": "boolean", "default": False, "description": "Проверить без публикации"}},
            "required": ["text"]}},
        {"name": "tg_send_photo", "description": "Опубликовать фото с подписью в канал.",
         "inputSchema": {"type": "object", "properties": {
            "photo_url": {"type": "string"}, "caption": {"type": "string", "default": ""},
            "channel": {"type": "string", "default": "travel"}}, "required": ["photo_url"]}},
        {"name": "tg_channels", "description": "Список доступных каналов-алиасов.", "inputSchema": {"type": "object", "properties": {}}},
    ]

def call_tool(name, args):
    args = args or {}
    if name == "tg_channels":
        return {"content": [{"type": "text", "text": json.dumps(CHANNELS, ensure_ascii=False)}]}
    if name == "tg_channel_info":
        chat = CHANNELS.get(args.get("channel", "travel"), args.get("channel", "travel"))
        r = api("getChat", {"chat_id": chat})
        res = r.get("result") or {}
        count = api("getChatMemberCount", {"chat_id": chat}).get("result")
        out = {"title": res.get("title"), "username": res.get("username"), "id": res.get("id"),
               "type": res.get("type"), "members": count, "ok": r.get("ok"), "error": r.get("description")}
        return {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "isError": not r.get("ok")}
    if name == "tg_send_message":
        text = (args.get("text") or "").strip()
        chat = CHANNELS.get(args.get("channel", "travel"), args.get("channel", "travel"))
        if not text:
            return {"content": [{"type": "text", "text": "empty text"}], "isError": True}
        if args.get("dry_run"):
            return {"content": [{"type": "text", "text": json.dumps({"ok": True, "dry_run": True, "chat": chat, "chars": len(text)})}]}
        r = api("sendMessage", {"chat_id": chat, "text": text,
                                "disable_web_page_preview": "true" if args.get("disable_preview") else "false"})
        if not r.get("ok"):
            return {"content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)[:400]}], "isError": True}
        m = r["result"]
        url = "https://t.me/%s/%s" % ((m.get("chat") or {}).get("username"), m.get("message_id"))
        return {"content": [{"type": "text", "text": json.dumps({"ok": True, "message_id": m.get("message_id"), "url": url}, ensure_ascii=False)}]}
    if name == "tg_send_photo":
        chat = CHANNELS.get(args.get("channel", "travel"), args.get("channel", "travel"))
        r = api("sendPhoto", {"chat_id": chat, "photo": args.get("photo_url", ""), "caption": args.get("caption", "")})
        if not r.get("ok"):
            return {"content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)[:400]}], "isError": True}
        m = r["result"]
        url = "https://t.me/%s/%s" % ((m.get("chat") or {}).get("username"), m.get("message_id"))
        return {"content": [{"type": "text", "text": json.dumps({"ok": True, "message_id": m.get("message_id"), "url": url}, ensure_ascii=False)}]}
    return {"content": [{"type": "text", "text": "unknown tool: " + name}], "isError": True}

def reply(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n"); sys.stdout.flush()

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        method = msg.get("method")
        mid = msg.get("id")
        if mid is None:
            continue
        if method == "initialize":
            reply({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": PROTO,
                   "capabilities": {"tools": {}}, "serverInfo": {"name": "telegram-goodtravel", "version": "1.0.0"}}})
        elif method == "tools/list":
            reply({"jsonrpc": "2.0", "id": mid, "result": {"tools": tool_list()}})
        elif method == "tools/call":
            p = msg.get("params") or {}
            try:
                res = call_tool(p.get("name"), p.get("arguments"))
            except Exception as e:
                res = {"content": [{"type": "text", "text": str(e)[:300]}], "isError": True}
            reply({"jsonrpc": "2.0", "id": mid, "result": res})
        elif method == "ping":
            reply({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            reply({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}})

if __name__ == "__main__":
    main()
