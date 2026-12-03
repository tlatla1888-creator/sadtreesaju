import asyncio, json, os
from playwright.async_api import async_playwright
from PIL import Image

URL = "https://sadtreesaju.vercel.app/?mode=tarot"
DL = "/workspace/downloads"

async def main():
    out = open("/workspace/tmpcheck/live_out.txt", "w")
    os.makedirs(DL, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        resp = await page.goto(URL, wait_until="networkidle")
        out.write("final url: " + page.url + " status: " + str(resp.status) + "\n")
        await page.evaluate("localStorage.clear(); sessionStorage.clear()")
        await page.reload(wait_until="networkidle")
        out.write("menus: " + json.dumps(await page.eval_on_selector_all(".mode-name", "els=>els.map(e=>e.textContent)"), ensure_ascii=False) + "\n")

        # birth 1967-03-08
        await page.click("#sajuToggle")
        await page.select_option("#selYear", "1967")
        await page.select_option("#selMonth", "3")
        await page.select_option("#selDay", "8")
        await page.select_option("#selHour", "")
        await page.click("#sajuSave")
        await page.wait_for_timeout(400)
        out.write("saju saved: " + str(await page.evaluate("localStorage.getItem('tarot_birth_profile')")) + "\n")

        async def draw(mode, n, wait_ms=3400):
            await page.click(f'.mode[data-mode="{mode}"]')
            await page.wait_for_timeout(200)
            await page.click("#shuffleBtn")
            await page.wait_for_timeout(1400)
            for i in range(n):
                await page.eval_on_selector(f'.fan-card[data-i="{i}"]', "el=>el.click()")
                await page.wait_for_timeout(120)
            await page.wait_for_timeout(wait_ms)
            stages = await page.eval_on_selector_all(".rstage", "els=>els.map(e=>e.innerText)")
            out.write(f"\n===== {mode} stages={len(stages)} cards={await page.locator('.rstage--tarot .draw').count()} =====\n")
            for k, s in enumerate(stages):
                out.write(f"--- stage {k+1} ---\n" + s[:1800] + "\n")
            return stages

        await draw("today", 1)
        await page.screenshot(path="/workspace/tmpcheck/live_today.png", full_page=True)

        stages = await draw("money", 3)
        # element shots for composite
        await page.locator(".rstage--tarot .rstage-head").scroll_into_view_if_needed()
        await page.wait_for_timeout(300)
        await page.screenshot(path="/workspace/tmpcheck/live_tarot_top.png")
        await page.locator(".rstage--saju").screenshot(path="/workspace/tmpcheck/live_saju.png")
        await page.locator(".rstage--fuse").screenshot(path="/workspace/tmpcheck/live_fuse.png")
        await page.screenshot(path="/workspace/tmpcheck/live_money_full.png", full_page=True)

        # assertions
        checks = {
            "three stages": len(stages) == 3,
            "stage1 header": "타로가 보는 운세" in stages[0],
            "stage2 header": "사주가 보는 운세" in stages[1],
            "stage3 header": "통합 해석" in stages[2],
            "saju background": "일간" in stages[1] and "부족" in stages[1],
            "fusion action": "먼저 할 일" in stages[2],
            "three cards": await page.locator(".rstage--tarot .draw").count() == 3,
        }
        out.write("\nCHECKS: " + json.dumps(checks, ensure_ascii=False) + "\n")
        out.write("ERRORS: " + json.dumps(errs, ensure_ascii=False) + "\n")

        # composite: tarot top + saju + fuse
        imgs = [Image.open("/workspace/tmpcheck/live_tarot_top.png").convert("RGB"),
                Image.open("/workspace/tmpcheck/live_saju.png").convert("RGB"),
                Image.open("/workspace/tmpcheck/live_fuse.png").convert("RGB")]
        w = max(i.width for i in imgs)
        gap = 16
        H = sum(i.height for i in imgs) + gap * (len(imgs) - 1)
        canvas = Image.new("RGB", (w, H), (245, 240, 229))
        y = 0
        for im in imgs:
            canvas.paste(im, (0, y))
            y += im.height + gap
        canvas.save(os.path.join(DL, "saju-tarot-fusion-preview.png"), optimize=True)
        out.write("preview size: %dx%d\n" % canvas.size)
        await b.close()
    out.close()

asyncio.run(main())
