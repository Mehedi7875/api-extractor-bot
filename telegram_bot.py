#!/usr/bin/env python3
"""Telegram bot: send a website link, get API endpoints back.
Set BOT_TOKEN env. Uses extract.py logic + JS bundle scan."""
import os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import re, json, urllib.request, urllib.parse
from extract import fetch
from urllib.parse import urljoin

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
    def log_message(self,*a): pass
threading.Thread(target=lambda: HTTPServer(('0.0.0.0', int(os.environ.get('PORT','3000'))), H).serve_forever(), daemon=True).start()


TOKEN = os.environ.get("BOT_TOKEN","")
API = f"https://api.telegram.org/bot{TOKEN}"

def send(chat, text):
    data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000]}).encode()
    urllib.request.urlopen(f"{API}/sendMessage", data=data, timeout=20)

def extract(base):
    html = fetch(base)
    js = sorted(set(urljoin(base, m) for m in re.findall(r'<script[^>]+src=["\']([^"\']+)', html)))
    texts = [html]
    for u in js[:30]:
        try: texts.append(fetch(u))
        except Exception: pass
    blob = "\n".join(texts)
    found = set()
    for p in [r'["\']((?:https?://[^"\']+)?/(?:api|v\d+|graphql|rest)[^"\']*)["\']',
              r'fetch\(\s*["\']([^"\']+)["\']',
              r'["\'](https?://[^"\']*(?:api|graphql)[^"\']*)["\']']:
        for m in re.findall(p, blob):
            if len(m) < 300 and "${" not in m:
                found.add(urljoin(base, m))
    for path in ["/openapi.json","/swagger.json","/api/openapi.json","/api/docs"]:
        try:
            tx=fetch(urljoin(base,path))
            if "openapi" in tx[:2000].lower() or "swagger" in tx[:2000].lower():
                found.add(urljoin(base,path))
        except Exception: pass
    return sorted(found)

def main():
    offset = 0
    while True:
        try:
            with urllib.request.urlopen(f"{API}/getUpdates?offset={offset}&timeout=30", timeout=40) as r:
                updates = json.load(r).get("result", [])
        except Exception:
            continue
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            text = (msg.get("text") or "").strip()
            chat = (msg.get("chat") or {}).get("id")
            if not chat:
                continue
            if text.startswith("http"):
                send(chat, "API খুঁজছি...")
                try:
                    eps = extract(text.split()[0])
                    send(chat, f"{len(eps)}টা endpoint পেলাম:\n" + "\n".join(eps[:50]) if eps else "কোনো API পেলাম না, login লাগতে পারে।")
                except Exception as e:
                    send(chat, f"হলো না: {e}")
            else:
                send(chat, "Website-এর link পাঠাও, API বের করে দেবো।")

if __name__ == "__main__":
    import time
    while True:
        try: main()
        except Exception as e: print("bot error",e); time.sleep(10)