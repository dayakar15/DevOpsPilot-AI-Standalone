"""Optional browser smoke test (requires installed Playwright + Chromium). Uses a temporary SQLite DB."""
import os, sys, time, tempfile, subprocess
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
def wait(url):
    for _ in range(60):
        try:
            with urlopen(url,timeout=1) as r:
                if r.status==200: return
        except Exception: time.sleep(.5)
    raise RuntimeError("Server readiness timeout: "+url)
with tempfile.TemporaryDirectory() as temp:
    env={**os.environ,"DATABASE_URL":"sqlite:///"+str(Path(temp)/"smoke.sqlite3"),"JWT_SECRET":"browser-smoke-secret-test-only-012345678901234567","OLLAMA_URL":"http://127.0.0.1:9"}
    backend=subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000"],cwd=root/"backend",env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    frontend=subprocess.Popen(["node",str(root/"frontend/node_modules/vite/bin/vite.js"),"--host","127.0.0.1","--port","5173","--strictPort"],cwd=root/"frontend",stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        wait("http://127.0.0.1:8000/api/v1/health")
        wait("http://127.0.0.1:5173")
        with sync_playwright() as p:
            exe=os.getenv("CHROMIUM_EXECUTABLE")
            browser=p.chromium.launch(headless=True,executable_path=exe or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1440,"height":900})
            page.set_default_timeout(10000)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto("http://127.0.0.1:5173")
            page.get_by_role("button",name="Create account",exact=True).click()
            page.get_by_label("Full name").fill("Demo Engineer")
            page.get_by_label("Email address").fill("demo@example.test")
            page.get_by_label("Password",exact=True).fill("Demo-only-secret-123")
            page.get_by_role("button",name="Create account",exact=True).click()
            page.get_by_role("link",name="Create a project").click()
            page.get_by_label("Project name").fill("Order Management API")
            page.get_by_label("Description").fill("Browser smoke test")
            page.get_by_role("button",name="Create project").click()
            page.locator(".project-card").filter(has_text="Order Management API").wait_for()
            page.get_by_role("link",name="Log analyzer").click()
            page.get_by_role("button",name="Load demo sample").click()
            page.get_by_role("button",name="Analyze and save evidence").click()
            page.get_by_role("heading",name="Recurring patterns").wait_for()
            page.get_by_role("link",name="Incidents",exact=True).click()
            page.get_by_label("Incident title").fill("Controlled demo failure")
            page.get_by_label("Affected service").fill("Order API")
            page.get_by_label("Severity",exact=True).select_option("high")
            page.get_by_label("DEMO - simulated logs").check()
            page.get_by_role("button",name="Create incident").click()
            page.get_by_role("button",name="Generate report").click()
            page.get_by_text("Latest report · v1",exact=False).wait_for()
            page.get_by_role("button",name="Approve",exact=True).click()
            page.get_by_text("approved",exact=True).wait_for()
            page.get_by_label("Status",exact=True).select_option("resolved")
            page.locator(".result-top .status").filter(has_text="resolved").wait_for()
            page.get_by_role("link",name="Overview",exact=True).click()
            page.get_by_role("heading",name="Engineering overview").wait_for()
            page.get_by_text("Controlled demo failure",exact=True).wait_for()
            page.screenshot(path=os.getenv("SMOKE_SCREENSHOT",str(Path(temp)/"dashboard.png")))
            page.get_by_role("link",name="Analytics",exact=True).click()
            page.get_by_role("heading",name="Engineering analytics").wait_for()
            page.get_by_role("button",name="Sign out").click()
            page.get_by_role("heading",name="Welcome back").wait_for()
            assert not errors, errors
            browser.close()
        print("PASS: registration, project creation, demo log analysis, incident report, approval, resolution, dashboard, analytics and sign out via Chromium")
    finally:
        frontend.terminate();backend.terminate()
        frontend.wait(timeout=10);backend.wait(timeout=10)
