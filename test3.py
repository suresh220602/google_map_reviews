# import time
# import re
# from datetime import datetime
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
# from pymongo import MongoClient
# from pymongo.errors import DuplicateKeyError

# # MongoDB setup
# client = MongoClient('mongodb://localhost:27017/')  
# db = client['golisoda_reviews']  
# collection = db['reviews']  

# # Create a unique index to prevent duplicates
# collection.create_index([("reviewer_name", 1), ("review_date", 1), ("review_text", 1)], unique=True)

# chrome_driver = "/usr/local/bin/chromedriver"

# chrome_options = Options()
# chrome_options.add_argument('--disable-gpu')
# chrome_options.add_argument('--start-maximized')
# # chrome_options.add_argument('--headless')  

# service = Service(chrome_driver)
# browser = webdriver.Chrome(service=service, options=chrome_options)

# url = 'https://maps.app.goo.gl/ocVsqgo7gCoQh5fL9?g_st=ipc'
# browser.get(url)
# time.sleep(5)

# # --- helpers ---
# def element_exists(parent, selector):
#     try:
#         parent.find_element(By.CSS_SELECTOR, selector)
#         return True
#     except:
#         return False

# # Function to insert review into MongoDB immediately
# def insert_review_immediately(review_data):
#     try:
#         # Add a unique identifier for the review
#         review_text_hash = hash(review_data['review_text'][:10]) if review_data['review_text'] else 0
#         review_data['_id'] = f"{review_data['reviewer_name']}_{review_data['review_date']}_{review_text_hash}"
        
#         # Try to insert the review
#         result = collection.insert_one(review_data)
#         print(f"✅ Immediately inserted review from {review_data['reviewer_name']}")
#         return True
#     except DuplicateKeyError:
#         print(f"⏩ Skipped duplicate review from {review_data['reviewer_name']}")
#         return False
#     except Exception as e:
#         print(f"❌ Error inserting review: {e}")
#         # Try again without the custom _id if there was an error
#         try:
#             review_data.pop('_id', None)
#             result = collection.insert_one(review_data)
#             print(f"✅ Inserted review from {review_data['reviewer_name']} (without custom ID)")
#             return True
#         except Exception as e2:
#             print(f"❌ Failed to insert review after retry: {e2}")
#             return False

# # --- open reviews tab ---
# try:
#     WebDriverWait(browser, 15).until(
#         EC.element_to_be_clickable((By.XPATH, '//button[contains(., "Reviews")]'))
#     ).click()
#     time.sleep(3)

#     # Sort by "Newest"
#     try:
#         sort_button = WebDriverWait(browser, 10).until(
#             EC.element_to_be_clickable((By.XPATH, '//button[@aria-label="Sort reviews"]'))
#         )
#         browser.execute_script("arguments[0].click();", sort_button)
#         time.sleep(1)

#         newest_option = WebDriverWait(browser, 10).until(
#             EC.element_to_be_clickable((By.XPATH, '//div[@role="menuitemradio" and .//div[text()="Newest"]]'))
#         )
#         browser.execute_script("arguments[0].click();", newest_option)
#         time.sleep(2)
#     except TimeoutException:
#         print("⚠️ Could not apply 'Newest' sorting — continuing with default sort.")

# except TimeoutException:
#     print("❌ Couldn't open reviews section for the restaurant.")

# # --- infinite scrolling with immediate insertion ---
# inserted_count = 0
# processed_count = 0
# processed_review_ids = set()  # Track processed reviews to avoid duplicates
# max_empty_cycles = 10  # Stop after this many scrolls with no new content
# empty_cycles = 0

# print("🔄 Starting infinite scrolling to load all reviews...")

# while empty_cycles < max_empty_cycles:
#     try:
#         # Find the scroll container
#         scroll_container = browser.find_element(By.CSS_SELECTOR, "div.m6QErb.DxyBCb.kA9KIf.dS8AEf")
        
#         # Scroll to the bottom of the container
#         browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
#         time.sleep(2)  # Wait for new content to load
        
#         # Get all currently visible reviews
#         review_elements = browser.find_elements(By.CSS_SELECTOR, "div.jftiEf")
#         print(f"📋 Found {len(review_elements)} reviews so far")
        
#         # Process any new reviews
#         new_reviews_found = False
#         for i, r in enumerate(review_elements):
#             try:
#                 # Generate a unique ID for this review element
#                 try:
#                     element_id = r.id
#                 except:
#                     element_id = f"review_{i}_{hash(str(r.location))}"
                
#                 # Skip if we've already processed this review
#                 if element_id in processed_review_ids:
#                     continue
                
#                 # Mark this review as processed
#                 processed_review_ids.add(element_id)
#                 new_reviews_found = True
                
#                 # Extract review data
#                 try:
#                     reviewer_name = r.find_element(By.CSS_SELECTOR, "div.d4r55").text
#                 except NoSuchElementException:
#                     reviewer_name = ""

#                 try:
#                     review_date = r.find_element(By.CSS_SELECTOR, "span.rsqaWe").text
#                 except NoSuchElementException:
#                     review_date = ""

#                 try:
#                     rating_elem = r.find_element(By.CSS_SELECTOR, "span.kvMYJc")
#                     rating = rating_elem.get_attribute("aria-label").split(" ")[0]
#                 except NoSuchElementException:
#                     rating = ""

#                 try:
#                     review_text = r.find_element(By.CSS_SELECTOR, "span.wiI7pd").text
#                 except NoSuchElementException:
#                     review_text = ""

#                 # Local guide + num reviews
#                 reviewer_info = r.find_element(By.CSS_SELECTOR, "div.RfnDt").text if element_exists(r, "div.RfnDt") else ""
#                 local_guide = "Yes" if "Local Guide" in reviewer_info else "No"
#                 num_reviews = ""
#                 if "·" in reviewer_info:
#                     parts = [p.strip() for p in reviewer_info.split("·")]
#                     for part in parts:
#                         if "review" in part.lower():
#                             num_reviews = part.split()[0]

#                 # Owner response
#                 owner_response = ""
#                 if element_exists(r, "div.CDe7pd"):
#                     owner_response = r.find_element(By.CSS_SELECTOR, "div.CDe7pd").text

#                 review_data = {
#                     "reviewer_name": reviewer_name,
#                     "review_date": review_date,
#                     "rating": rating,
#                     "review_text": review_text,
#                     "local_guide": local_guide,
#                     "num_reviews": num_reviews,
#                     "owner_response": owner_response,
#                     "scrape_timestamp": datetime.now(),
#                     "url": url
#                 }
                
#                 # Insert into MongoDB immediately
#                 if insert_review_immediately(review_data):
#                     inserted_count += 1
                
#                 processed_count += 1
                
#             except StaleElementReferenceException:
#                 print(f"⚠️ Stale element at position {i}, skipping...")
#                 continue
#             except Exception as e:
#                 print(f"❌ Error processing review {i}: {e}")
#                 continue
        
#         # Check if we found new reviews in this cycle
#         if new_reviews_found:
#             empty_cycles = 0  # Reset counter if we found new content
#             print(f"✨ Found new reviews, resetting empty cycle counter")
#         else:
#             empty_cycles += 1
#             print(f"🔁 No new reviews found this cycle ({empty_cycles}/{max_empty_cycles})")
            
#         # Check if we've reached the end (no more content to load)
#         current_height = browser.execute_script("return arguments[0].scrollHeight", scroll_container)
#         browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
#         time.sleep(2)
#         new_height = browser.execute_script("return arguments[0].scrollHeight", scroll_container)
        
#         if new_height == current_height:
#             empty_cycles += 1
#             print(f"📏 No additional content loaded ({empty_cycles}/{max_empty_cycles})")
#         else:
#             empty_cycles = 0  # Reset if we got new content
            
#     except Exception as e:
#         print(f"❌ Error during scrolling: {e}")
#         empty_cycles += 1
#         time.sleep(2)  # Wait a bit before retrying

# print(f"✅ Finished scrolling. Processed {processed_count} reviews. Inserted {inserted_count} new reviews.")

# # Final check for any remaining reviews
# try:
#     review_elements = browser.find_elements(By.CSS_SELECTOR, "div.jftiEf")
#     print(f"🔍 Final check: Found {len(review_elements)} total reviews")
# except Exception as e:
#     print(f"❌ Error in final check: {e}")

# browser.quit()



























import time
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError




# MongoDB setup
client = MongoClient('mongodb://localhost:27017/')  
db = client['golisoda_reviews2']  
collection = db['reviews2']  



# Create a unique index to prevent duplicates
collection.create_index([("reviewer_name", 1), ("review_date", 1), ("review_text", 1)], unique=True)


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

# --- helpers ---
def element_exists(parent, selector):
    try:
        parent.find_element(By.CSS_SELECTOR, selector)
        return True
    except:
        return False



def click_more_button(element):
    try:
        # Look for "More" button in the review
        more_buttons = element.find_elements(By.CSS_SELECTOR, 'button.w8nwRe.kyuRq')
        for button in more_buttons:
            if button.text == "More" or button.get_attribute("aria-label") == "See more":
                browser.execute_script("arguments[0].click();", button)
                time.sleep(0.5)
                return True
    except Exception as e:
        print(f"Error clicking 'More' button: {e}")
    return False


def get_complete_text(element, main_selector, expanded_selector):
    try:
        # First try to get the text as is
        text = element.find_element(By.CSS_SELECTOR, main_selector).text
        
        # Check if there's a "More" button and click it
        if click_more_button(element):
            # After clicking, try to get the expanded text
            try:
                expanded_text = element.find_element(By.CSS_SELECTOR, expanded_selector).text
                if expanded_text and len(expanded_text) > len(text):
                    text = expanded_text
            except:
                pass  
                
        return text
    except NoSuchElementException:
        return ""
    except Exception as e:
        print(f"Error getting complete text: {e}")
        return ""



def is_clean_key(key):
    if not key or len(key) > 50:
        return False
    # Remove unwanted characters and check if meaningful
    clean_key = re.sub(r'[^a-zA-Z0-9_\s]', '', key.lower()).strip()
    return len(clean_key) >= 2 and not clean_key.isnumeric()




def extract_metadata(review_element, review_text):
    metadata = {}
    metadata_keys = set()
    
    # 1. Extract from structured metadata elements (if they exist)
    try:
        for item in review_element.find_elements(By.CSS_SELECTOR, "div.PBK6be"):
            try:
                key_elem = item.find_element(By.CSS_SELECTOR, "span.RfDO5c > span[style*='font-weight']")
                value_elem = item.find_elements(By.CSS_SELECTOR, "span.RfDO5c")[-1]
                
                key = key_elem.text.strip(':').strip()
                value = value_elem.text.strip()
                if is_clean_key(key):
                    metadata[key] = value
                    metadata_keys.add(key)
            except:
                continue
    except:
        pass
    
    # 2. Extract from bold tags pattern (e.g., "<b>Service:</b> Excellent")
    try:
        for b_tag in review_element.find_elements(By.CSS_SELECTOR, "span > b"):
            try:
                full_text = b_tag.find_element(By.XPATH, "..").text
                if ":" in full_text:
                    key, val = map(str.strip, full_text.split(":", 1))
                    if is_clean_key(key):
                        metadata[key] = val
                        metadata_keys.add(key)
            except:
                continue
    except:
        pass
    
    # 3. Extract from review text patterns (fallback)
    if not metadata and review_text:
        patterns = {
            "service": r"service\s*[:=]\s*([^\n,;]+)",
            "wait_time": r"wait\s*time\s*[:=]\s*([^\n,;]+)", 
            "food_quality": r"food\s*quality\s*[:=]\s*([^\n,;]+)",
            "ambience": r"ambience\s*[:=]\s*([^\n,;]+)",
            "price": r"price\s*[:=]\s*([^\n,;]+)",
            "cleanliness": r"cleanliness\s*[:=]\s*([^\n,;]+)",
            "staff": r"staff\s*[:=]\s*([^\n,;]+)",
            "location": r"location\s*[:=]\s*([^\n,;]+)",
            "taste": r"taste\s*[:=]\s*([^\n,;]+)",
            "value": r"value\s*for\s*money\s*[:=]\s*([^\n,;]+)"
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, review_text, re.IGNORECASE)
            if match and is_clean_key(key):
                metadata[key] = match.group(1).strip()
                metadata_keys.add(key)
    
    return metadata if metadata else {"note": "no metadata found"}

def insert_review_immediately(review_data):
    try:
        # Add a unique identifier for the review
        review_text_hash = hash(review_data['review_text'][:10]) if review_data['review_text'] else 0
        review_data['_id'] = f"{review_data['reviewer_name']}_{review_data['review_date']}_{review_text_hash}"
        
        # Try to insert the review
        result = collection.insert_one(review_data)
        print(f"Immediately inserted review from {review_data['reviewer_name']}")
        return True
    except DuplicateKeyError:
        print(f"Skipped duplicate review from {review_data['reviewer_name']}")
        return False
    except Exception as e:
        print(f"Error inserting review: {e}")
        # Try again without the custom _id if there was an error
        try:
            review_data.pop('_id', None)
            result = collection.insert_one(review_data)
            print(f"Inserted review from {review_data['reviewer_name']} (without custom ID)")
            return True
        except Exception as e2:
            print(f"Failed to insert review after retry: {e2}")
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
        print("Could not apply 'Newest' sorting — continuing with default sort.")

except TimeoutException:
    print("Couldn't open reviews section for the restaurant.")

# --- infinite scrolling with immediate insertion ---
inserted_count = 0
processed_count = 0
processed_review_ids = set()  
max_empty_cycles = 10
empty_cycles = 0

print("Starting infinite scrolling to load all reviews...")

while empty_cycles < max_empty_cycles:
    try:
        # Find the scroll container
        scroll_container = browser.find_element(By.CSS_SELECTOR, "div.m6QErb.DxyBCb.kA9KIf.dS8AEf")
        
        # Scroll to the bottom of the container
        browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
        time.sleep(2)  
        
        # Get all currently visible reviews
        review_elements = browser.find_elements(By.CSS_SELECTOR, "div.jftiEf")
        print(f"Found {len(review_elements)} reviews so far")
        
        # Process any new reviews
        new_reviews_found = False
        for i, r in enumerate(review_elements):
            try:
                # Generate a unique ID for this review element
                try:
                    element_id = r.id
                except:
                    element_id = f"review_{i}_{hash(str(r.location))}"
                
                # Skip if we've already processed this review
                if element_id in processed_review_ids:
                    continue
                
                # Mark this review as processed
                processed_review_ids.add(element_id)
                new_reviews_found = True
                
                # Extract review data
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

                # Get complete review text (click "More" if needed)
                review_text = get_complete_text(r, "span.wiI7pd", "span.wiI7pd")

                # Local guide + num reviews
                reviewer_info = r.find_element(By.CSS_SELECTOR, "div.RfnDt").text if element_exists(r, "div.RfnDt") else ""
                local_guide = "Yes" if "Local Guide" in reviewer_info else "No"
                num_reviews = ""
                if "·" in reviewer_info:
                    parts = [p.strip() for p in reviewer_info.split("·")]
                    for part in parts:
                        if "review" in part.lower():
                            num_reviews = part.split()[0]

                # Owner response (click "More" if needed)
                owner_response = ""
                if element_exists(r, "div.CDe7pd"):
                    # Click "More" button in owner response if it exists
                    owner_response_element = r.find_element(By.CSS_SELECTOR, "div.CDe7pd")
                    click_more_button(owner_response_element)
                    owner_response = owner_response_element.text

                # Extract metadata from the review
                metadata = extract_metadata(r, review_text)

                review_data = {
                    "reviewer_name": reviewer_name,
                    "review_date": review_date,
                    "rating": rating,
                    "review_text": review_text,
                    "local_guide": local_guide,
                    "num_reviews": num_reviews,
                    "owner_response": owner_response,
                    "metadata": metadata,
                    "scrape_timestamp": datetime.now(),
                }
                
                # Insert into MongoDB immediately
                if insert_review_immediately(review_data):
                    inserted_count += 1
                
                processed_count += 1
                
            except StaleElementReferenceException:
                print(f"Stale element at position {i}, skipping...")
                continue
            except Exception as e:
                print(f"Error processing review {i}: {e}")
                continue
        
        # Check if we found new reviews in this cycle
        if new_reviews_found:
            empty_cycles = 0 
            print(f"Found new reviews, resetting empty cycle counter")
        else:
            empty_cycles += 1
            print(f"No new reviews found this cycle ({empty_cycles}/{max_empty_cycles})")
            
        # Check if we've reached the end (no more content to load)
        current_height = browser.execute_script("return arguments[0].scrollHeight", scroll_container)
        browser.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scroll_container)
        time.sleep(2)
        new_height = browser.execute_script("return arguments[0].scrollHeight", scroll_container)
        
        if new_height == current_height:
            empty_cycles += 1
            print(f"No additional content loaded ({empty_cycles}/{max_empty_cycles})")
        else:
            empty_cycles = 0  
            
    except Exception as e:
        print(f"Error during scrolling: {e}")
        empty_cycles += 1
        time.sleep(2)  

print(f"Finished scrolling. Processed {processed_count} reviews. Inserted {inserted_count} new reviews.")

# Final check for any remaining reviews
try:
    review_elements = browser.find_elements(By.CSS_SELECTOR, "div.jftiEf")
    print(f"🔍 Final check: Found {len(review_elements)} total reviews")
except Exception as e:
    print(f"Error in final check: {e}")

browser.quit()