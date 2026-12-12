"""Capture demo screenshots + video of the ScreenKit demo UI.

Usage: python demo/shoot.py [--url http://127.0.0.1:8081/]
Requires the demo server running (python -m screenkit.demo_server).
Screenshots go to demo/screenshots/, video to demo/demo-video.mp4.
"""

import argparse
import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "demo", "screenshots")
os.makedirs(SHOTS, exist_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8081/")
    args = ap.parse_args()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=os.path.join(ROOT, "demo"),
            record_video_size={"width": 1280, "height": 900},
        )
        page = ctx.new_page()
        page.goto(args.url, wait_until="networkidle")
        page.wait_for_timeout(800)
        page.screenshot(path=os.path.join(SHOTS, "01-landing.png"))
        print("01 landing saved")

        page.click("button[data-persona='strong']")
        page.wait_for_selector("#summary .rec", timeout=180000)
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOTS, "02-strong-summary.png"),
                        full_page=True)
        print("02 strong summary saved")

        page.goto(args.url, wait_until="networkidle")
        page.wait_for_timeout(800)
        page.click("button[data-persona='weak']")
        page.wait_for_selector("#summary .rec", timeout=180000)
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(SHOTS, "03-weak-summary.png"),
                        full_page=True)
        print("03 weak summary saved")

        ctx.close()
        browser.close()

    webm = sorted(glob.glob(os.path.join(ROOT, "demo", "*.webm")),
                  key=os.path.getmtime)[-1]
    mp4 = os.path.join(ROOT, "demo", "demo-video.mp4")
    subprocess.run(["ffmpeg", "-y", "-i", webm, "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4],
                   check=True, capture_output=True)
    os.remove(webm)
    print(f"video saved: {mp4}")


if __name__ == "__main__":
    main()
