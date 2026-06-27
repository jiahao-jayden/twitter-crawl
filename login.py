"""一次性手动登录，保存 session 到 twitter_session.json"""
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # 有界面，方便手动登录
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto("https://twitter.com/login")
        print("请在浏览器里完成登录，登录成功后回到终端按回车...")
        input()

        await context.storage_state(path="twitter_session.json")
        print("✅ session 已保存到 twitter_session.json")
        await browser.close()

asyncio.run(main())
