"""Screenshot every dashboard tab, in both modes, from the EXTRACTED package.

Real browser, real Streamlit server, real synthetic campaign. Nothing is mocked.
"""
import subprocess, sys, time, socket, os
from pathlib import Path

PROD = Path("/tmp/pkgverify/extracted/C22_Sentinel_Prototype_Vedavit_Dave/stage4/sentinel_product")
DATA = PROD / "demo" / "synthetic_campaign"
OUT = Path("/tmp/pkgverify/shots"); OUT.mkdir(parents=True, exist_ok=True)
PORT = 8641

TABS = ["Live Shadow Queue", "Account Risk Journey", "Campaign Evaluation",
        "Failure Pathways", "Cohort Comparison", "Model Health & Evidence",
        "Pilot & Intervention Framework"]

env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH="/opt/pw-browsers")
srv = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", str(PROD / "dashboard.py"),
     "--server.port", str(PORT), "--server.headless", "true",
     "--browser.gatherUsageStats", "false", "--server.address", "127.0.0.1"],
    cwd=str(PROD), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
for _ in range(90):
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=1).close(); break
    except OSError:
        time.sleep(1)
else:
    srv.terminate(); raise SystemExit("streamlit did not start")
time.sleep(4)

from playwright.sync_api import sync_playwright

def fill(page, mode_live, with_history=True, as_of=None, trades=None, udata=None, hist=None):
    page.goto(f"http://127.0.0.1:{PORT}", wait_until="networkidle", timeout=90_000)
    page.wait_for_timeout(6000)
    if mode_live:
        page.get_by_text("Live shadow (campaign in progress)", exact=True).click()
        page.wait_for_timeout(3500)
    page.wait_for_selector("section[data-testid=\"stSidebar\"] input[type=\"text\"]", timeout=90_000)
    boxes = page.locator('section[data-testid="stSidebar"] input[type="text"]')
    vals = [str(trades or DATA / "Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"),
            str(DATA / "M1_XAUUSD_synthetic.csv"),
            str(udata or DATA / "Campaign 99 Data 06 Apr 2026 Traders only (1D).csv"),
            str(hist or DATA / "history") if with_history else "",
            as_of or ""]
    for i, v in enumerate(vals):
        if v:
            boxes.nth(i).fill(v)
            page.wait_for_timeout(250)
    page.get_by_role("button", name="Replay" if not mode_live else "Shadow-score").click()
    page.wait_for_timeout(9000)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium-1194/chrome-linux/chrome", args=["--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 1680, "height": 1150}, device_scale_factor=2)

    for mode_live, tag in ((False, "post"), (True, "live")):
        fill(pg, mode_live, as_of="2026-04-06 12:00:00" if mode_live else None)
        for i, t in enumerate(TABS, 1):
            pg.get_by_role("tab", name=t).click()
            pg.wait_for_timeout(2600)
            pg.screenshot(path=str(OUT / f"{tag}_{i}_{t.split()[0].lower()}.png"),
                          full_page=True)
            print("shot", tag, i, t)

    # the complete-history cohort view
    comp = DATA / "complete_history_campaign_35"
    fill(pg, False,
         trades=comp / "Campaign 35 Data 09 Mar 2026 XAUUSD only (1D).csv",
         udata=comp / "Campaign 35 Data 09 Mar 2026 Traders only (1D).csv",
         hist=comp / "history")
    pg.get_by_role("tab", name="Cohort Comparison").click()
    pg.wait_for_timeout(2600)
    pg.screenshot(path=str(OUT / "post_5b_cohort_complete_history.png"), full_page=True)
    print("shot complete-history cohort")

    # a refusal
    pg.goto(f"http://127.0.0.1:{PORT}", wait_until="networkidle", timeout=90_000)
    pg.wait_for_timeout(6000)
    boxes = pg.locator('section[data-testid="stSidebar"] input[type="text"]')
    boxes.nth(0).fill(str(DATA / "BROKEN_missing_column_Campaign 99 Data 06 Apr 2026 XAUUSD only (1D).csv"))
    boxes.nth(1).fill(str(DATA / "M1_XAUUSD_synthetic.csv"))
    pg.get_by_role("button", name="Replay").click()
    pg.wait_for_timeout(6000)
    pg.screenshot(path=str(OUT / "post_8_refusal.png"), full_page=True)
    print("shot refusal")
    b.close()

srv.terminate()
print("done")
