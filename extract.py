#!/usr/bin/env python3
"""Extract API endpoints from a website: fetch page + JS bundles, find fetch/axios/XHR URLs."""
import re, sys, json
from urllib.parse import urljoin, urlparse
import urllib.request

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        try:
            data = r.read()
        except Exception as e:
            data = getattr(e, "partial", b"") or b""
        return data.decode("utf-8", "ignore")

def main():
    if len(sys.argv) < 2:
        print("usage: extract.py <url>"); return
    base = sys.argv[1]
    html = fetch(base)
    js_urls = sorted(set(urljoin(base, m) for m in re.findall(r'<script[^>]+src=["\']([^"\']+)', html)))
    texts = [html]
    for u in js_urls[:30]:
        try: texts.append(fetch(u))
        except Exception: pass
    blob = "\n".join(texts)
    patterns = [
        r'["\']((?:https?://[^"\']+)?/(?:api|v\d+|graphql|rest)[^"\']*)["\']',
        r'fetch\(\s*["\']([^"\']+)["\']',
        r'axios\.(?:get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']',
        r'["\'](https?://[^"\']*(?:api|graphql)[^"\']*)["\']',
    ]
    found = set()
    for p in patterns:
        for m in re.findall(p, blob):
            if len(m) < 300 and "${" not in m:
                found.add(urljoin(base, m))
    # Probe common OpenAPI/Swagger docs (public GET only)
    for path in ["/openapi.json","/swagger.json","/api/openapi.json","/api/docs","/swagger","/.well-known/openapi.json"]:
        try:
            t=fetch(urljoin(base,path))
            if "openapi" in t[:2000].lower() or "swagger" in t[:2000].lower():
                found.add(urljoin(base,path))
                for ep in re.findall(r'"(/[^"]+)"\s*:\s*\{\s*"(?:get|post|put|delete|patch)"', t):
                    found.add(urljoin(base,ep))
        except Exception: pass
    print(json.dumps({"site": base, "js_files": len(js_urls),
                      "endpoints": sorted(found)}, indent=2))

if __name__ == "__main__":
    main()
