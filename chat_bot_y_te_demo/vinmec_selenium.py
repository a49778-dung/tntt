# vinmec_selenium.py
import time
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def _new_driver(headless: bool = True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,900")
    options.add_argument("--lang=vi-VN")
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    driver.set_page_load_timeout(30)
    return driver


def tim_kiem_vinmec(query: str, limit: int = 5, headless: bool = True):
    """
    Selenium mở trang tìm kiếm -> nhập query -> Enter -> parse kết quả.
    Chỉ lấy link bài viết/bệnh (tránh menu).
    """
    driver = _new_driver(headless=headless)
    try:
        driver.get("https://www.vinmec.com/vie/tim-kiem/")
        time.sleep(3)

        search_box = None
        selectors = [
            "input[type='search']",
            "input[placeholder*='Tìm']",
            "input[placeholder*='tìm']",
            "input[aria-label*='Tìm']",
        ]
        for css in selectors:
            els = driver.find_elements(By.CSS_SELECTOR, css)
            if els:
                search_box = els[0]
                break

        if not search_box:
            return []

        search_box.clear()
        search_box.send_keys(query)
        search_box.send_keys(Keys.ENTER)
        time.sleep(5)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        anchors = soup.find_all("a", href=True)

        allow_parts = ["/bai-viet/", "/benh/", "/trieu-chung/"]

        results = []
        seen = set()
        for a in anchors:
            href = (a.get("href") or "").strip()
            title = a.get_text(" ", strip=True)

            if not href or not title:
                continue
            if len(title) < 15:
                continue
            if not any(part in href for part in allow_parts):
                continue

            link = href if href.startswith("http") else "https://www.vinmec.com" + href
            if link in seen:
                continue
            seen.add(link)

            results.append({"title": title, "link": link})
            if len(results) >= limit:
                break

        return results
    finally:
        driver.quit()


def lay_noi_dung_vinmec_selenium(link: str, headless: bool = True):
    """
    Mở link bài viết bằng Selenium và lấy toàn bộ nội dung bài (full text).
    Dùng Selenium để tránh trường hợp requests không lấy được nội dung.
    """
    driver = _new_driver(headless=headless)
    try:
        driver.get(link)
        time.sleep(5)

        soup = BeautifulSoup(driver.page_source, "html.parser")

        # thử vùng nội dung phổ biến
        content = soup.select_one("div.article-content")

        # fallback: nếu Vinmec đổi layout
        if not content:
            content = soup.select_one("article")
        if not content:
            # fallback mạnh hơn: tìm div lớn có nhiều text
            candidates = soup.find_all("div")
            best = None
            best_len = 0
            for c in candidates:
                txt = c.get_text(" ", strip=True)
                if len(txt) > best_len:
                    best_len = len(txt)
                    best = c
            content = best

        if not content:
            return ""

        text = content.get_text("\n", strip=True)

        # loại vài dòng rác thường gặp
        lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
        cleaned = "\n".join(lines)

        return cleaned
    finally:
        driver.quit()
