"""End-to-end login check with Selenium (Chrome).

Prerequisites:
  pip install -r requirements-dev.txt        # selenium 4.6+ auto-manages ChromeDriver
  python manage.py runserver                 # site at http://127.0.0.1:8000/
Credentials come from the environment so no password is committed:
  MEWWOOF_USER=rifat MEWWOOF_PASS=... python tests/selenium_login_test.py
Screenshots of each step are saved to tests/screenshots/.
"""
import os
import sys
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.environ.get("MEWWOOF_URL", "http://127.0.0.1:8000")
USER = os.environ.get("MEWWOOF_USER")
PASSWORD = os.environ.get("MEWWOOF_PASS")
SHOTS = Path(__file__).parent / "screenshots"


def main():
    if not USER or not PASSWORD:
        sys.exit("Set MEWWOOF_USER and MEWWOOF_PASS environment variables.")
    SHOTS.mkdir(exist_ok=True)
    driver = webdriver.Chrome()
    wait = WebDriverWait(driver, 10)
    try:
        driver.get(BASE_URL)
        driver.save_screenshot(str(SHOTS / "1_home.png"))

        driver.find_element(By.LINK_TEXT, "Login").click()
        wait.until(EC.presence_of_element_located((By.NAME, "username")))
        driver.save_screenshot(str(SHOTS / "2_login_page.png"))

        driver.find_element(By.NAME, "username").send_keys(USER)
        driver.find_element(By.NAME, "password").send_keys(PASSWORD)
        driver.save_screenshot(str(SHOTS / "3_filled.png"))
        driver.find_element(By.CSS_SELECTOR, "form button[type=submit]").click()

        wait.until(EC.presence_of_element_located((By.PARTIAL_LINK_TEXT, f"Hello, {USER}")))
        driver.save_screenshot(str(SHOTS / "4_logged_in.png"))
        assert "Logout" in driver.page_source
        print("PASS: login succeeded and the home page shows the user's greeting.")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
