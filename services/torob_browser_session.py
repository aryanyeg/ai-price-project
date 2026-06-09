# services/torob_browser_session.py
"""
Playwright-backed helper that opens a real browser (headed), lets the user solve CAPTCHA,
exports cookies and attaches a requests.Session() to a target client (torob_integration client).

Security & usage notes:
- You must manually solve the CAPTCHA when the browser opens.
- This script exports cookies to be reused by requests.Session() so your backend
  uses the same trusted session as the browser.
- Do NOT use automatic captcha solving services.
"""
from __future__ import annotations

import os
import json
import time
import logging
from typing import Optional, List
import requests

logger = logging.getLogger(__name__)

# Paths for persistent profile and cookie storage (adjust if needed; prefer absolute path for services)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PLAYWRIGHT_PROFILE_DIR = os.path.join(BASE_DIR, "..", "playwright_profile")
COOKIES_PATH = os.path.join(PLAYWRIGHT_PROFILE_DIR, "torob_cookies.json")
os.makedirs(os.path.dirname(COOKIES_PATH), exist_ok=True)

# Browser-like headers for requests.Session created after cookie export
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://torob.com/",
    "Origin": "https://torob.com",
}


# ----------------------
# Cookie helpers
# ----------------------
def save_cookies_to_file(cookies_list: List[dict], path: str = COOKIES_PATH) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cookies_list, f, ensure_ascii=False, indent=2)
    except Exception:
        logger.exception("save_cookies_to_file failed")


def load_cookies_from_file(path: str = COOKIES_PATH) -> Optional[List[dict]]:
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        logger.exception("load_cookies_from_file failed")
        return None


def cookies_to_jar(cookies_list: List[dict]) -> requests.cookies.RequestsCookieJar:
    jar = requests.cookies.RequestsCookieJar()
    for c in cookies_list:
        name = c.get("name")
        value = c.get("value")
        domain = c.get("domain") or c.get("host") or ""
        path = c.get("path", "/")
        if name is None or value is None:
            continue
        jar.set(name, value, domain=domain, path=path)
    return jar


def cookies_look_fresh(cookies_list: List[dict]) -> bool:
    # Simple heuristic: file exists & not empty => usable. More advanced checks can use 'expires'.
    return bool(cookies_list)


# ----------------------
# Playwright bootstrap (robust, human-in-the-loop)
# ----------------------
def bootstrap_and_export(
    initial_url: str,
    headless: bool = False,
    chrome_executable_path: Optional[str] = None,
    user_data_dir: Optional[str] = None,
    wait_seconds_after_solve: int = 2,
    timeout_seconds: int = 300,
) -> List[dict]:
    """
    Launch a persistent Playwright browser context (headed by default), navigate to initial_url,
    wait for manual CAPTCHA solve if present, then export cookies as a list of dicts.

    - initial_url: The exact URL to open (provide the /details API URL for direct challenge).
    - chrome_executable_path: optional path to an installed Chrome binary to reduce detection.
    - user_data_dir: profile dir for Playwright (defaults to PLAYWRIGHT_PROFILE_DIR).
    """
    try:
        from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
    except Exception as e:
        logger.exception("Playwright not installed or available")
        raise RuntimeError("Playwright missing. Install: pip install playwright && python -m playwright install chromium") from e

    if user_data_dir is None:
        user_data_dir = PLAYWRIGHT_PROFILE_DIR
    os.makedirs(user_data_dir, exist_ok=True)

    with sync_playwright() as p:
        browser_type = p.chromium

        launch_args = [
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-infobars",
            "--disable-blink-features=AutomationControlled",
            "--disable-features=IsolateOrigins,site-per-process",
        ]
        launch_options = {
            "headless": headless,
            "args": launch_args,
            "viewport": {"width": 1366, "height": 768},
            "locale": "fa-IR",
        }
        if chrome_executable_path:
            launch_options["executable_path"] = chrome_executable_path

        # persistent context stores cookies & localStorage on disk
        ctx = browser_type.launch_persistent_context(user_data_dir, **launch_options)

        # light anti-detection init scripts
        try:
            ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false});")
            ctx.add_init_script("Object.defineProperty(navigator, 'languages', {get: () => ['fa-IR','fa','en-US','en']});")
            ctx.add_init_script("window.chrome = { runtime: {} };")
        except Exception:
            pass

        # open page within context
        page = ctx.new_page()

        # set some headers / UA fallback
        try:
            page.set_extra_http_headers({
                "Accept-Language": BROWSER_HEADERS.get("Accept-Language", "fa-IR,fa;q=0.9"),
                "Referer": BROWSER_HEADERS.get("Referer", "https://torob.com/"),
            })
            # page.set_user_agent via extra headers
            page.set_extra_http_headers({"User-Agent": BROWSER_HEADERS["User-Agent"]})
        except Exception:
            pass

        # go to the URL
        try:
            page.goto(initial_url, timeout=60000)
        except PWTimeout:
            try:
                page.goto(initial_url, timeout=30000)
            except Exception:
                pass

        # perform small human-like interactions
        try:
            import random, time as _t
            w = page.viewport_size["width"]
            h = page.viewport_size["height"]
            for _ in range(4):
                x = random.randint(int(w * 0.2), int(w * 0.8))
                y = random.randint(int(h * 0.2), int(h * 0.8))
                page.mouse.move(x, y, steps=10)
                _t.sleep(0.12)
        except Exception:
            pass

        # quick check for captcha markers
        try:
            snippet = page.content().lower()[:20000]
        except Exception:
            snippet = ""

        captcha_markers = ("captcha", "g-recaptcha", "turnstile", "please verify", "recaptcha")
        if any(tok in snippet for tok in captcha_markers):
            logger.info("CAPTCHA detected on page. Please solve it in the opened browser.")
            print("\n--- CAPTCHA detected ---")
            print("Please solve the CAPTCHA in the opened browser window.")
            print("After solving, press ENTER here to continue (or wait).")
            try:
                input("Press ENTER after you solved the CAPTCHA (Ctrl+C to abort)...")
            except KeyboardInterrupt:
                pass
            # allow some time for server to finalize session after solve
            time.sleep(wait_seconds_after_solve)
        else:
            # give small time for JS tokens to settle
            time.sleep(1.0)

        # export cookies from context
        try:
            cookies = ctx.cookies()
            cookies_list = [dict(c) for c in cookies]
        except Exception:
            logger.exception("Failed to export cookies from Playwright context")
            cookies_list = []

        # persist cookies
        try:
            save_cookies_to_file(cookies_list)
        except Exception:
            pass

        # close context (profile persists)
        try:
            ctx.close()
        except Exception:
            pass

        return cookies_list


# ----------------------
# Public function to attach session to torob client
# ----------------------
def ensure_torob_session(torob_instance, prk: Optional[str] = None, force_refresh: bool = False,
                         headless: bool = False, chrome_executable_path: Optional[str] = None,
                         user_data_dir: Optional[str] = None, initial_url: Optional[str] = None) -> requests.Session:
    """
    Ensure torob_instance has a requests.Session() that includes cookies exported from
    a human-validated browser session. Steps:
    - if existing session present and force_refresh is False -> reuse
    - if saved cookies exist and not forcing -> use them
    - otherwise open a browser to initial_url for manual solve and extract cookies
    Returns attached requests.Session() (and sets torob_instance._session or .session).
    """
    # 1) reuse existing session if available
    session = None
    if hasattr(torob_instance, "_session") and isinstance(getattr(torob_instance, "_session"), requests.Session):
        session = getattr(torob_instance, "_session")
    elif hasattr(torob_instance, "session") and isinstance(getattr(torob_instance, "session"), requests.Session):
        session = getattr(torob_instance, "session")

    if session and not force_refresh:
        session.headers.update(BROWSER_HEADERS)
        return session

    # 2) try load persisted cookies
    cookies_list = load_cookies_from_file()
    if cookies_list and cookies_look_fresh(cookies_list) and not force_refresh:
        session = requests.Session()
        session.headers.update(BROWSER_HEADERS)
        session.cookies.update(cookies_to_jar(cookies_list))
        try:
            torob_instance._session = session
        except Exception:
            torob_instance.session = session
        return session

    # 3) interactive browser bootstrap (manual captcha solve)
    if not initial_url:
        if prk:
            initial_url = f"https://api.torob.com/v4/base-product/details/?prk={prk}"
        else:
            initial_url = "https://torob.com/"

    cookies = bootstrap_and_export(initial_url=initial_url, headless=headless,
                                   chrome_executable_path=chrome_executable_path,
                                   user_data_dir=user_data_dir)

    if not cookies:
        raise RuntimeError("bootstrap_and_export returned no cookies; cannot build session")

    session = requests.Session()
    session.headers.update(BROWSER_HEADERS)
    session.cookies.update(cookies_to_jar(cookies))

    # add retries adapter
    try:
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        retries = Retry(total=3, backoff_factor=0.4, status_forcelist=[429,500,502,503,504])
        session.mount("https://", HTTPAdapter(max_retries=retries))
        session.mount("http://", HTTPAdapter(max_retries=retries))
    except Exception:
        pass

    # attach
    try:
        torob_instance._session = session
    except Exception:
        torob_instance.session = session

    return session
