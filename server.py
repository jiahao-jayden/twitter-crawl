"""Twitter → RSS 服务。运行: uvicorn server:app --host 0.0.0.0 --port 8765"""
import time, os
from fastapi import FastAPI
from fastapi.responses import Response
from playwright.async_api import async_playwright

app = FastAPI()
_cache: dict = {}
_TTL = 3600  # 1小时缓存

SESSION = "twitter_session.json"

async def _scrape(username: str) -> list[dict]:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            storage_state=SESSION,
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        )
        page = await ctx.new_page()
        await page.goto(f"https://twitter.com/{username}", wait_until="networkidle", timeout=30000)
        tweets = await page.evaluate("""() => {
            const arts = document.querySelectorAll('article[data-testid="tweet"]');
            return Array.from(arts).slice(0, 15).map(a => ({
                text: a.querySelector('[data-testid="tweetText"]')?.innerText || '',
                time: a.querySelector('time')?.getAttribute('datetime') || '',
                link: a.querySelector('a[href*="/status/"]')?.href || ''
            })).filter(t => t.link);
        }""")
        await browser.close()
    return tweets


def _rss(username: str, tweets: list[dict]) -> str:
    items = ""
    for t in tweets:
        text = t["text"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        items += f"""<item>
  <title>{text[:80]}</title>
  <link>{t['link']}</link>
  <pubDate>{t['time']}</pubDate>
  <description>{text}</description>
</item>\n"""
    return f"""<?xml version="1.0"?>
<rss version="2.0"><channel>
<title>@{username} on X</title>
<link>https://twitter.com/{username}</link>
{items}</channel></rss>"""


@app.get("/twitter/{username}")
async def twitter_feed(username: str):
    now = time.time()
    cached = _cache.get(username)
    if cached and now - cached["ts"] < _TTL:
        tweets = cached["tweets"]
    else:
        if not os.path.exists(SESSION):
            return Response("请先运行 login.py", status_code=503)
        tweets = await _scrape(username)
        _cache[username] = {"tweets": tweets, "ts": now}
    return Response(_rss(username, tweets), media_type="application/rss+xml")
