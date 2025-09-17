import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

chrome_driver = "/usr/local/bin/chromedriver"

chrome_options = Options()
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--start-maximized')
# chrome_options.add_argument('--headless')  

service = Service(chrome_driver)
browser = webdriver.Chrome(service=service, options=chrome_options)

url = 'https://maps.app.goo.gl/ocVsqgo7gCoQh5fL9?g_st=ipc'
browser.get(url)
time.sleep(5)

try:
    # Click Reviews tab
    WebDriverWait(browser, 15).until(
        EC.element_to_be_clickable((By.XPATH, '//button[contains(., "Reviews")]'))
    ).click()
    time.sleep(3)

    # Try to sort by "Newest"
    try:
        sort_button = WebDriverWait(browser, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Sort reviews"]'))
        )
        browser.execute_script("arguments[0].click();", sort_button)
        time.sleep(1)

        newest_option = WebDriverWait(browser, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//div[@role="menuitemradio" and .//div[text()="Newest"]]'))
        )
        browser.execute_script("arguments[0].click();", newest_option)
        time.sleep(2)
    except TimeoutException:
        print("⚠️ Could not apply 'Newest' sorting — continuing with default sort.")
    
    # Scroll to load more reviews
    scroll_container = browser.find_element(By.CSS_SELECTOR, "div.m6QErb.DxyBCb.kA9KIf.dS8AEf")
    for _ in range(5):
        browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
        time.sleep(2)

except TimeoutException:
    print("❌ Couldn't open reviews section for the restaurant.")
