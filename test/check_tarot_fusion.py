import asyncio, json
from playwright.async_api import async_playwright

URL = "http://localhost:8000/tarot.html"
MODES = [("today", 1), ("money", 3), ("job", 3), ("health", 3), ("rest", 2), ("relation", 3)]

async def main():
    out = open("/workspace/tmpcheck/t3_out.txt", "w")
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        await page.goto(URL, wait_until="networkidle")
        await page.evaluate("localStorage.clear(); sessionStorage.clear()")
        await page.reload(wait_until="networkidle")
        out.write("menus: " + json.dumps(await page.eval_on_selector_all(".mode-name", "els=>els.map(e=>e.textContent)"), ensure_ascii=False) + "\n")
        out.write("tabs: " + json.dumps(await page.eval_on_selector_all(".tabs .tab", "els=>els.map(e=>e.innerText)"), ensure_ascii=False) + "\n")

        await page.click("#sajuToggle")
        await page.select_option("#selYear", "1967")
        await page.select_option("#selMonth", "3")
        await page.select_option("#selDay", "8")
        await page.select_option("#selHour", "")
        await page.click("#sajuSave")
        await page.wait_for_timeout(400)

        for mode, n in MODES:
            await page.click(f'.mode[data-mode="{mode}"]')
            await page.click("#shuffleBtn")
            await page.wait_for_timeout(1350)
            picks = await page.locator(".fan-card:not(.dim)").count()
            for i in range(n):
                await page.eval_on_selector(f'.fan-card[data-i="{i}"]', "el=>el.click()")
                await page.wait_for_timeout(100)
            await page.wait_for_timeout(1900)
            stages = await page.locator(".rstage").count()
            sj = await page.locator(".rstage--saju .sj-row").count()
            fuse = await page.locator(".rstage--fuse .fuse-row").count()
            cards = await page.locator(".rstage--tarot .draw").count()
            title = await page.locator(".rstage--fuse .rstage-lead").first.inner_text()
            out.write(f"{mode}: picks={picks}/{n} stages={stages} cards={cards} sj={sj} fuse={fuse} | {title[:80]}\n")
            if mode == "money":
                await page.locator(".rstage--tarot").screenshot(path="/workspace/tmpcheck/money_tarot.png")
                await page.locator(".rstage--fuse").screenshot(path="/workspace/tmpcheck/money_fuse.png")
            if mode == "rest":
                await page.locator(".rstage--tarot").screenshot(path="/workspace/tmpcheck/rest_tarot.png")
            if mode == "relation":
                await page.locator(".rstage--tarot").screenshot(path="/workspace/tmpcheck/relation_tarot.png")

        # history
        await page.click('.tab[data-view="history"]')
        await page.wait_for_timeout(300)
        out.write("history items: %d\n" % await page.locator(".hist-item").count())
        out.write("history labels: " + json.dumps(await page.eval_on_selector_all(".hist-mode", "els=>els.map(e=>e.textContent)"), ensure_ascii=False) + "\n")
        await page.locator(".hist-item").first.click()
        await page.wait_for_timeout(400)
        out.write("detail stages: %d\n" % await page.locator("#detailBody .rstage").count())
        await page.click("#backBtn")
        await page.click('.tab[data-view="read"]')

        # amulet
        await page.locator("#amuletBtn").click()
        await page.wait_for_timeout(1800)
        msg = await page.locator("#amuletMsg").inner_text() if not await page.locator("#amuletMsg").is_hidden() else "(hidden)"
        out.write("amulet: " + msg[:200] + "\n")
        out.write("ERRORS: " + json.dumps(errs, ensure_ascii=False))
        await b.close()
    out.close()

asyncio.run(main())
