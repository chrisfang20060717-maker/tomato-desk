#!/usr/bin/env python3
"""依 SPEC.md §5 的驗收標準 A1–A13 逐條測試 index.html。
用 Playwright 的模擬時鐘快轉時間（不用真的等 25 分鐘）。
用法：python3 tests/acceptance.py   （需要 playwright）
輸出：每條 ✅/❌，以及 tests/shots/ 的截圖。
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = (ROOT / "index.html").as_uri()
SHOTS = ROOT / "tests" / "shots"
results = []


def check(code, ok, detail=""):
    results.append((code, bool(ok), detail))


def text(pg, sel):
    return pg.locator(sel).inner_text().strip()


def run_focus(pg, minutes=25):
    pg.click("#startBtn")
    pg.clock.run_for(minutes * 60 * 1000 + 1000)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 860})
        ctx.set_default_timeout(4000)   # 卡住就算失敗，不要一直等
        pg = ctx.new_page()
        pg.clock.install()
        pg.on("dialog", lambda d: d.accept())
        pg.goto(URL)

        # A1 初始畫面
        off = pg.eval_on_selector("#ring", "e => parseFloat(e.style.strokeDashoffset)")
        check("A1", text(pg, "#time") == "25:00" and text(pg, "#phaseLabel") == "專注" and abs(off) < 0.5,
              f"time={text(pg, '#time')} label={text(pg, '#phaseLabel')} offset={off:.2f}")

        # A2 開始／暫停
        pg.click("#startBtn"); pg.clock.run_for(3000 + 300)   # 畫面每 250ms 更新一次，多跑一點
        t1, btn = text(pg, "#time"), text(pg, "#startBtn")
        pg.click("#startBtn"); pg.clock.run_for(5000)
        t2 = text(pg, "#time")
        check("A2", t1 == "24:57" and btn == "暫停" and t2 == "24:57", f"開始 3 秒後={t1} 按鈕={btn} 暫停 5 秒後={t2}")
        pg.click("#resetBtn")

        # A3 新增任務
        pg.fill("#taskInput", "   "); pg.click("#addForm button")
        blank = pg.locator(".task").count()
        pg.fill("#taskInput", "讀第五週講義"); pg.fill("#estInput", "2"); pg.press("#taskInput", "Enter")
        check("A3", blank == 0 and pg.locator(".task").count() == 1 and "🍅 0/2" in text(pg, ".task .count"),
              f"空白新增後={blank} 筆；新增後={pg.locator('.task').count()} 筆 {text(pg, '.task .count')}")

        # A4 選任務跑完一輪
        pg.click(".task .title")
        cur = text(pg, "#current")
        run_focus(pg)
        check("A4", "🍅 1/2" in text(pg, ".task .count") and text(pg, "#todayCount") == "1"
              and text(pg, "#todayMin") == "25" and text(pg, "#time") == "05:00"
              and text(pg, "#phaseLabel").startswith("短休息"),
              f"目前任務={cur} 任務={text(pg, '.task .count')} 今日={text(pg, '#todayCount')}顆/{text(pg, '#todayMin')}分 "
              f"下一段={text(pg, '#phaseLabel')} {text(pg, '#time')}")
        pg.screenshot(path=str(SHOTS / "desktop-after-1.png"))

        # A5 第 4 輪後長休息
        for _ in range(3):
            pg.click("#skipBtn")          # 跳過休息回到專注
            run_focus(pg)
        check("A5", text(pg, "#phaseLabel").startswith("長休息") and text(pg, "#time") == "15:00",
              f"第 4 輪後={text(pg, '#phaseLabel')} {text(pg, '#time')}")

        # A7 跳過／重設不算
        pg.click("#skipBtn")
        before = text(pg, "#todayCount")
        pg.click("#startBtn"); pg.clock.run_for(5 * 60 * 1000); pg.click("#skipBtn")
        pg.click("#startBtn"); pg.clock.run_for(5 * 60 * 1000); pg.click("#resetBtn")
        after = text(pg, "#todayCount")
        check("A7", before == after, f"跳過與重設前={before} 後={after}")

        # A10 分頁標題（先切回專注階段）
        pg.click(".phases button[data-phase=focus]")
        pg.click("#startBtn"); pg.clock.run_for(2000)
        title = pg.title()
        check("A10", "專注中" in title and ":" in title, f"title={title}")

        # A6 重新整理後接續：結束時間點不變，畫面顯示的剩餘時間 = 結束時間 − 現在
        #（模擬時鐘在 reload 時會往前跳幾秒，所以不能直接比重整前後的畫面數字）
        pg.clock.run_for(10 * 60 * 1000)
        end_before = pg.evaluate("JSON.parse(localStorage.getItem('tomato.timer')).endAt")
        pg.reload(); pg.clock.run_for(500)
        end_after = pg.evaluate("JSON.parse(localStorage.getItem('tomato.timer')).endAt")
        expect_s = pg.evaluate("Math.ceil((JSON.parse(localStorage.getItem('tomato.timer')).endAt - Date.now()) / 1000)")
        def secs(s): m, s2 = s.split(":"); return int(m) * 60 + int(s2)
        shown = text(pg, "#time")
        check("A6", end_before == end_after and abs(secs(shown) - expect_s) <= 1 and pg.locator(".task").count() == 1
              and text(pg, "#todayCount") == "4" and text(pg, "#startBtn") == "暫停",
              f"結束時間點不變={end_before == end_after} 畫面={shown} 應為約 {expect_s // 60:02d}:{expect_s % 60:02d} "
              f"仍在計時={text(pg, '#startBtn') == '暫停'} 任務={pg.locator('.task').count()} 今日={text(pg, '#todayCount')}")
        pg.click("#resetBtn")

        # A9 空白鍵
        pg.click("h1")
        pg.keyboard.press(" "); pg.clock.run_for(1000)
        running = text(pg, "#startBtn") == "暫停"
        pg.keyboard.press(" ")
        paused = text(pg, "#startBtn") == "開始"
        pg.click("#taskInput"); pg.keyboard.press(" ")
        not_started = text(pg, "#startBtn") == "開始"
        pg.fill("#taskInput", "")
        check("A9", running and paused and not_started, f"空白鍵開始={running} 再按暫停={paused} 輸入框內不觸發={not_started}")

        # A8 設定
        try:
            pg.click("#settingsBtn")
            pg.fill("input[name=focus]", "50"); pg.click("#saveSettings")
            pg.click("#resetBtn")
            t50 = text(pg, "#time")
            pg.click("#settingsBtn")
            pg.fill("input[name=focus]", "999"); pg.click("#saveSettings")
            pg.wait_for_function("JSON.parse(localStorage.getItem('tomato.settings')).focus !== 50", timeout=2000)
            closed = pg.evaluate("!document.querySelector('#settingsDlg').open")
            val = pg.evaluate("JSON.parse(localStorage.getItem('tomato.settings')).focus")
            check("A8", t50 == "50:00" and closed and val == 90, f"改 50 後重設={t50}；輸入 999 後對話框關閉={closed}、存成={val}")
        except Exception as e:
            check("A8", False, "操作卡住：" + str(e).splitlines()[0])
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d => d.close())")
        pg.evaluate("localStorage.setItem('tomato.settings', JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('tomato.settings')), {focus: 25})))")
        pg.reload(); pg.click("#resetBtn")

        # A11 完成與清除
        pg.fill("#taskInput", "整理筆記"); pg.press("#taskInput", "Enter")
        pg.locator(".task").filter(has_text="讀第五週講義").locator("input[type=checkbox]").check()
        last = pg.locator(".task").last
        moved = "讀第五週講義" in last.inner_text() and "done" in (last.get_attribute("class") or "")
        pg.click("#clearDone")
        remain = [t.strip() for t in pg.locator(".task .title").all_inner_texts()]
        check("A11", moved and remain == ["整理筆記"], f"完成後移到最下並劃線={moved} 清除後剩下={remain}")

        # A13 長條圖
        bars = pg.locator(".bar").count()
        today_last = "today" in (pg.locator(".bar").last.get_attribute("class") or "")
        check("A13", bars == 7 and today_last, f"柱子={bars} 最後一根是今天={today_last}")
        pg.screenshot(path=str(SHOTS / "desktop.png"), full_page=True)

        # A12 手機寬度
        m = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        m.set_default_timeout(4000)
        mp = m.new_page(); mp.goto(URL)
        mp.fill("#taskInput", "讀第五週講義")
        try:
            mp.click("#addForm button"); clickable = True
        except Exception:
            clickable = False
        sw = mp.evaluate("document.documentElement.scrollWidth")
        offscreen = mp.evaluate("""() => [...document.querySelectorAll('button, input')]
            .filter(e => e.offsetParent !== null)
            .map(e => e.getBoundingClientRect())
            .filter(r => r.left < 0 || r.right > window.innerWidth + 1).length""")
        check("A12", sw <= 390 and offscreen == 0 and clickable,
              f"scrollWidth={sw} 超出畫面的按鈕={offscreen} 新增按鈕點得到={clickable}")
        mp.screenshot(path=str(SHOTS / "mobile.png"), full_page=True)
        b.close()

    order = {f"A{i}": i for i in range(1, 14)}
    results.sort(key=lambda r: order[r[0]])
    for code, ok, detail in results:
        print(("✅ " if ok else "❌ ") + code + "：" + detail)
    fails = sum(not ok for _, ok, _ in results)
    print(f"\n通過 {len(results) - fails} / {len(results)} 條")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
