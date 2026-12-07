"""Click through the pass-the-phone evening and fail if a secret leaks."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"D:\КИМИ\Вечер-игры")
SHOTS = ROOT / "работа" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
URL = ROOT.joinpath("index.html").as_uri()
FACTS = ["на столе чайник", "последней пришла Лена", "играет Цой", "едим пиццу"]


def shot(page, name):
    page.screenshot(path=str(SHOTS / name))


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        )
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(URL, wait_until="domcontentloaded")
        page.wait_for_selector("text=Весь вечер")
        shot(page, "01-home.png")
        page.get_by_text("Весь вечер").click()
        page.wait_for_selector("[data-screen=names]")
        page.get_by_role("button", name="Дальше").click()
        page.wait_for_selector("[data-screen=facts]")
        inputs = page.locator("[data-fact]")
        assert inputs.count() == 4
        for i, fact in enumerate(FACTS):
            inputs.nth(i).fill(fact)
        page.get_by_role("button", name="Запомнил. Раздать").click()

        spy_seen = 0
        for i in range(4):
            page.wait_for_selector("[data-screen=cover]")
            cover = page.locator("#app").inner_text()
            for fact in FACTS:
                if fact in cover:
                    raise SystemExit(f"leak on cover before player {i}: {fact}")
            if "Ты шпион" in cover:
                raise SystemExit(f"spy leaked on cover {i}")
            shot(page, f"02-cover-{i}.png")
            page.get_by_role("button", name="Показать").click()
            page.wait_for_selector("[data-screen=secret]")
            secret = page.locator("#app").inner_text()
            is_spy = "Ты шпион" in secret
            if is_spy:
                spy_seen += 1
                if i == 0:
                    raise SystemExit("dealer who typed facts was the spy")
                for fact in FACTS:
                    if fact in secret:
                        raise SystemExit(f"fact leaked to spy: {fact}")
                shot(page, "03-spy.png")
            else:
                for fact in FACTS:
                    if fact not in secret:
                        raise SystemExit(f"citizen {i} missing fact: {fact}")
                if i == 0:
                    shot(page, "04-citizen.png")
            page.get_by_role("button", name="Закрыл. Передать").click()

        if spy_seen != 1:
            raise SystemExit(f"expected 1 spy, got {spy_seen}")
        page.wait_for_selector("[data-screen=timer]")
        shot(page, "05-timer.png")
        page.get_by_role("button", name="К голосованию").click()
        page.wait_for_selector("[data-screen=vote]")
        page.locator("[data-act=accuse]").nth(1).click()
        page.wait_for_selector("[data-screen=reveal]")
        shot(page, "06-reveal.png")

        # director: next game, public scene has no private limit, cover hides it
        page.get_by_role("button", name="Дальше").click()
        page.wait_for_selector("[data-screen=public]")
        scene = page.locator("h2").inner_text()
        shot(page, "07-scene.png")
        page.get_by_role("button", name="Все видели. Раздать").click()
        page.wait_for_selector("[data-screen=cover]")
        if "Только вопросы" in page.locator("#app").inner_text():
            raise SystemExit("limit leaked on director cover")
        page.get_by_role("button", name="Показать").click()
        page.wait_for_selector("[data-secret=limit]")
        limit = page.locator("[data-secret=limit]").inner_text()
        if not limit:
            raise SystemExit("empty limit")
        shot(page, "08-limit.png")
        page.get_by_role("button", name="Закрыл. Передать").click()
        page.wait_for_selector("[data-screen=cover]")
        if limit in page.locator("#app").inner_text():
            raise SystemExit("previous limit still on next cover")

        if errors:
            raise SystemExit("pageerror: " + " | ".join(errors))
        print("PASS", "scene:", scene[:40], "limit:", limit[:40])
        browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("FAIL", exc)
        sys.exit(1)
