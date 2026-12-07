"""Selenium UI tests for the CSC336 guestbook app.

Runs against the DEPLOYED app container (see Jenkinsfile Test stage),
never against localhost from the Jenkins host.
Base URL comes from APP_URL (default http://guestbook-app:5000).
"""

import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

APP_URL = os.environ.get("APP_URL", "http://guestbook-app:5000").rstrip("/")


@pytest.fixture(scope="function")
def driver():
    """Headless Chrome, fresh per test."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,800")
    # Use a system chromedriver when one is provided (e.g. apt install);
    # otherwise webdriver-manager downloads the matching driver.
    chromedriver_path = os.environ.get("CHROMEDRIVER_PATH")
    if chromedriver_path:
        service = Service(executable_path=chromedriver_path)
    else:
        service = Service(ChromeDriverManager().install())
    browser = webdriver.Chrome(service=service, options=options)
    browser.implicitly_wait(5)
    yield browser
    browser.quit()


def test_home_page_loads(driver):
    """Home page loads and shows the guestbook heading and notes list."""
    driver.get(APP_URL)

    heading = driver.find_element(By.ID, "guestbook-heading")
    assert "Guestbook" in heading.text

    # The notes list is always present in the DOM, but an empty <ul> has
    # zero height, so is_displayed() is False while there are no notes yet.
    # Presence in the DOM is the correct check here.
    notes_list = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "notes-list"))
    )
    assert notes_list is not None

    # The add-note form must be present.
    assert driver.find_element(By.ID, "note-form").is_displayed()
    assert driver.find_element(By.ID, "note-text").is_displayed()


def test_add_note_appears_in_list(driver):
    """A note submitted through the form appears in the notes list."""
    unique_note = f"Selenium test note {uuid.uuid4().hex[:8]}"

    driver.get(APP_URL)

    text_box = driver.find_element(By.ID, "note-text")
    text_box.clear()
    text_box.send_keys(unique_note)
    driver.find_element(By.ID, "note-submit").click()

    # After submit the app redirects back to / ; the page reloads, so a
    # reference to the notes list found before the load completes goes
    # stale. Re-locate the element on every poll instead.
    wait = WebDriverWait(driver, 15)
    wait.until(EC.url_to_be(APP_URL + "/"))
    wait.until(lambda d: unique_note in d.find_element(By.ID, "notes-list").text)
