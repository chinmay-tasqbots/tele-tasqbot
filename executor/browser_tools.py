import os
os.makedirs("screenshots", exist_ok=True)

async def tool_browser_navigate(url: str = "", query: str = "") -> dict:
    from playwright.async_api import async_playwright
    if query and not url:
        url = f"https://www.google.com/search?q={query}"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(2000)
        await page.screenshot(path="screenshots/browser.png")
        text = await page.inner_text("body")
        text = text[:3000]
        current_url = page.url
        await browser.close()
    return {"ok": True, "url": current_url, "text": text, "screenshot": "screenshots/browser.png"}

async def tool_browser_click(selector: str, url: str = "", **kwargs) -> dict:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        if url:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.click(selector, timeout=15000)
        await page.screenshot(path="screenshots/after_click.png")
        await browser.close()
    return {"ok": True, "screenshot": "screenshots/after_click.png"}

async def tool_browser_fill(selector: str, value: str, url: str = "", **kwargs) -> dict:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        if url:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.fill(selector, value)
        await page.screenshot(path="screenshots/after_fill.png")
        await browser.close()
    return {"ok": True, "screenshot": "screenshots/after_fill.png"}

async def tool_browser_get_text(url: str, selector: str = "body", **kwargs) -> dict:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        text = await page.inner_text(selector)
        text = text[:3000]
        await browser.close()
    return {"ok": True, "text": text}

async def tool_browser_screenshot(url: str = "", **kwargs) -> dict:
    from playwright.async_api import async_playwright
    path = "screenshots/browser_shot.png"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        if url:
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(2000)
        await page.screenshot(path=path)
        await browser.close()
    return {"ok": True, "screenshot": path}

async def tool_browser_wait(url: str, selector: str, timeout: int = 10000, **kwargs) -> dict:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_selector(selector, timeout=timeout)
        await page.screenshot(path="screenshots/after_wait.png")
        await browser.close()
    return {"ok": True, "screenshot": "screenshots/after_wait.png"}
