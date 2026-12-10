"""Checks the German consulate in Rome (RK-Termin) for free appointment slots.

You solve the CAPTCHA yourself: the script sends the image to your Telegram,
you reply with the text from your phone, and the script continues.
"""
import base64
import os
import re
import sys
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

URL = os.environ.get(
    "TARGET_URL",
    "https://service2.diplo.de/rktermin/extern/appointment_showMonth.do"
    "?locationCode=rom&realmId=433&categoryId=690",
)
TG = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}"
CHAT = str(os.environ["TELEGRAM_CHAT_ID"])
WAIT = int(os.environ.get("CAPTCHA_WAIT_SECONDS", "600"))
MONTHS = int(os.environ.get("MONTHS_TO_CHECK", "3"))

s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (personal appointment checker)"


def get(url):
    r = s.get(url, timeout=30)
    return r.url, BeautifulSoup(r.text, "html.parser")


def tg_text(msg):
    requests.post(f"{TG}/sendMessage", data={"chat_id": CHAT, "text": msg}, timeout=30)


def last_update_id():
    res = requests.get(f"{TG}/getUpdates", params={"offset": -1}, timeout=30).json().get("result", [])
    return res[-1]["update_id"] if res else 0


def wait_for_reply(after_update):
    """Return the text of your next Telegram message, or None after WAIT seconds."""
    offset, end = after_update + 1, time.time() + WAIT
    while time.time() < end:
        res = requests.get(f"{TG}/getUpdates", params={"offset": offset, "timeout": 50}, timeout=60).json()
        for u in res.get("result", []):
            offset = u["update_id"] + 1
            m = u.get("message", {})
            if str(m.get("chat", {}).get("id")) == CHAT and m.get("text"):
                return m["text"].strip()
    return None


def captcha_image(page_url, soup):
    # RK-Termin usually embeds the image as a base64 CSS background
    m = re.search(r"data:image/\w+;base64,([A-Za-z0-9+/=]+)", str(soup))
    if m:
        return base64.b64decode(m.group(1))
    img = soup.select_one("img[src*='captcha' i]")
    if img:
        return s.get(urljoin(page_url, img["src"]), timeout=30).content
    return None


def solve_captcha(page_url, soup):
    field = soup.find("input", attrs={"name": "captchaText"})
    if not field:
        return page_url, soup
    img = captcha_image(page_url, soup)
    if not img:
        tg_text("Found the CAPTCHA form but not the image; the page layout may have changed.")
        sys.exit(1)
    form = field.find_parent("form")
    upd = last_update_id()
    requests.post(
        f"{TG}/sendPhoto",
        data={"chat_id": CHAT, "caption": f"Reply with the CAPTCHA text ({WAIT // 60} min)"},
        files={"photo": ("captcha.jpg", img)},
        timeout=30,
    )
    answer = wait_for_reply(upd)
    if not answer:
        print("No CAPTCHA answer in time; skipping this run.")
        sys.exit(0)
    data = {i["name"]: i.get("value", "") for i in form.find_all("input") if i.get("name")}
    data["captchaText"] = answer
    for btn in form.find_all("input", attrs={"type": "submit"}):
        if btn.get("name"):
            data[btn["name"]] = btn.get("value", "")
            break
    r = s.post(urljoin(page_url, form.get("action") or page_url), data=data, timeout=30)
    return r.url, BeautifulSoup(r.text, "html.parser")


def slots(page_url, soup):
    return [
        f"{a.get_text(' ', strip=True)}: {urljoin(page_url, a['href'])}"
        for a in soup.select("a[href*='appointment_showDay']")
    ]


def next_month_link(page_url, soup):
    links = soup.select("a[href*='appointment_showMonth'][href*='dateStr']")
    # the last month link on the page points forward
    return urljoin(page_url, links[-1]["href"]) if links else None


def main():
    page_url, soup = solve_captcha(*get(URL))
    if soup.find("input", attrs={"name": "captchaText"}):
        tg_text("The CAPTCHA answer was wrong. I'll try again on the next run.")
        return
    found = slots(page_url, soup)
    for _ in range(MONTHS - 1):
        nxt = next_month_link(page_url, soup)
        if not nxt:
            break
        page_url, soup = get(nxt)
        found += slots(page_url, soup)
    if found:
        tg_text("URGENT: SLOTS FOUND, open a link and book now:\n" + "\n".join(found) + f"\n\nBook now: {URL}")
        print("\n".join(found))
    else:
        print("No slots.")
        if os.environ.get("NOTIFY_EMPTY") == "1":
            tg_text("Checked: no slots this time.")


if __name__ == "__main__":
    main()
