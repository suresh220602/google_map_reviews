import time
import csv
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

chrome_driver = "/usr/local/bin/chromedriver"

chrome_options = Options()
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--start-maximized')
chrome_options.add_argument('--headless')  

service = Service(chrome_driver)
browser = webdriver.Chrome(service=service, options=chrome_options)

url = 'https://maps.app.goo.gl/ocVsqgo7gCoQh5fL9?g_st=ipc'
browser.get(url)
time.sleep(5)

# --- helpers ---
def element_exists(parent, selector):
    try:
        parent.find_element(By.CSS_SELECTOR, selector)
        return True
    except:
        return False

# --- open reviews tab ---
try:
    WebDriverWait(browser, 15).until(
        EC.element_to_be_clickable((By.XPATH, '//button[contains(., "Reviews")]'))
    ).click()
    time.sleep(3)

    # Sort by "Newest"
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

except TimeoutException:
    print("❌ Couldn't open reviews section for the restaurant.")

# --- scroll all reviews ---
scroll_container = browser.find_element(By.CSS_SELECTOR, "div.m6QErb.DxyBCb.kA9KIf.dS8AEf")

last_height = 0
same_count = 0
while True:
    browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
    time.sleep(2)
    new_height = browser.execute_script("return arguments[0].scrollHeight", scroll_container)

    if new_height == last_height:
        same_count += 1
        if same_count >= 3:  # stop after 3 tries with no new content
            print("✅ All reviews loaded.")
            break
    else:
        same_count = 0
    last_height = new_height

# --- scrape reviews ---
reviews = []
review_elements = browser.find_elements(By.CSS_SELECTOR, "div.jftiEf")

for r in review_elements:
    try:
        reviewer_name = r.find_element(By.CSS_SELECTOR, "div.d4r55").text
    except NoSuchElementException:
        reviewer_name = ""

    try:
        review_date = r.find_element(By.CSS_SELECTOR, "span.rsqaWe").text
    except NoSuchElementException:
        review_date = ""

    try:
        rating_elem = r.find_element(By.CSS_SELECTOR, "span.kvMYJc")
        rating = rating_elem.get_attribute("aria-label").split(" ")[0]
    except NoSuchElementException:
        rating = ""

    try:
        review_text = r.find_element(By.CSS_SELECTOR, "span.wiI7pd").text
    except NoSuchElementException:
        review_text = ""

    # Local guide + num reviews
    reviewer_info = r.find_element(By.CSS_SELECTOR, "div.RfnDt").text if element_exists(r, "div.RfnDt") else ""
    local_guide = "Yes" if "Local Guide" in reviewer_info else "No"
    num_reviews = ""
    if "·" in reviewer_info:
        parts = [p.strip() for p in reviewer_info.split("·")]
        for part in parts:
            if "review" in part.lower():
                num_reviews = part.split()[0]

    # Owner response
    owner_response = ""
    if element_exists(r, "div.CDe7pd"):
        owner_response = r.find_element(By.CSS_SELECTOR, "div.CDe7pd").text

    reviews.append({
        "reviewer_name": reviewer_name,
        "review_date": review_date,
        "rating": rating,
        "review_text": review_text,
        "local_guide": local_guide,
        "num_reviews": num_reviews,
        "owner_response": owner_response,
        "scrape_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

print(f"📊 Collected {len(reviews)} reviews.")

# --- save to CSV ---
with open("google_reviews.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=reviews[0].keys())
    writer.writeheader()
    writer.writerows(reviews)

browser.quit()























