from html.parser import HTMLParser
import httpx

class _Txt(HTMLParser):
    def __init__(self): super().__init__(); self.out = []; self.skip = False
    def handle_starttag(self, t, a): self.skip = t in ("script", "style", "noscript")
    def handle_endtag(self, t):
        if t in ("script", "style", "noscript"): self.skip = False
    def handle_data(self, d):
        if not self.skip and d.strip(): self.out.append(d.strip())

async def browse_page(url: str) -> str:
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(headless=True)
            pg = await b.new_page()
            await pg.goto(url, timeout=20000, wait_until="domcontentloaded")
            txt = await pg.inner_text("body")
            await b.close()
            return txt[:8000]
    except ImportError:
        async with httpx.AsyncClient(follow_redirects=True, timeout=20) as c:
            r = await c.get(url, headers={"User-Agent": "Mozilla/5.0 Kerykon/1.0"})
            r.raise_for_status()
            p = _Txt(); p.feed(r.text)
            return "\n".join(p.out)[:8000]
