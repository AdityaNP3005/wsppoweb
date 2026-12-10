"""Headless Chrome visual and interactive check without opening any local server port.

Run:
    python3 tools/verify_visual.py [out_dir]
"""
from __future__ import annotations

import mimetypes
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/wsppoweb_shots")
OUT.mkdir(parents=True, exist_ok=True)
SITE = "https://wsppo.local"

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".webm": "video/webm",
    ".json": "application/json",
}


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
        )
        for width in (1280, 390):
            page = browser.new_page(viewport={"width": width, "height": 844 if width < 768 else 900})
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("console", lambda m: errors.append(f"console: {m.text}") if m.type == "error" else None)

            def handle_local(route):
                path = unquote(urlparse(route.request.url).path).lstrip("/") or "index.html"
                target = ROOT / path
                if target.is_dir():
                    target = target / "index.html"
                if not target.exists():
                    errors.append(f"404: /{path}")
                    route.fulfill(status=404, body="not found")
                    return
                ctype = MIME.get(target.suffix.lower()) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
                route.fulfill(status=200, content_type=ctype, body=target.read_bytes())

            page.route(f"{SITE}/**", handle_local)
            page.route("https://fonts.**", lambda r: r.abort())

            page.goto(f"{SITE}/", wait_until="load")
            page.wait_for_timeout(500)
            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            page.screenshot(path=str(OUT / f"hero-{width}.png"))
            page.screenshot(path=str(OUT / f"full-{width}.png"), full_page=True)

            if width == 1280:
                page.click('button[data-mode="top"]')
                page.wait_for_timeout(300)
                top_tag = page.text_content("#top-tag")
                page.screenshot(path=str(OUT / f"topmode-{width}.png"))

                page.locator("#method").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / f"method-{width}.png"))

                page.locator("#results").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / f"results-{width}.png"))

                page.locator("#ablation").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / f"ablation-{width}.png"))

                page.locator("#mechanism").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / f"mechanism-{width}.png"))

                page.locator("#robustness").scroll_into_view_if_needed()
                page.wait_for_timeout(300)
                page.screenshot(path=str(OUT / f"robustness-{width}.png"))

                img_stats = page.evaluate(
                    "() => Array.from(document.images).map(i => [i.getAttribute('src'), i.complete, i.naturalWidth])"
                )
                broken = [s for s in img_stats if not s[1] or s[2] == 0]
                print(f'Interactive: topMode tag="{top_tag}", images={len(img_stats)}, broken={len(broken)}')
                for b in broken:
                    errors.append(f"broken img: {b}")

            print(f"{width}px: overflow={overflow}px, errors={len(errors)}")
            for err in errors:
                print("  ERR:", err)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
