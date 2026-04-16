"""
scraper.py — Google Maps Selenium Scraper
==========================================
Scrapes Google Maps search results for biryani restaurants using Selenium.
No API key required. Extracts raw data: name, address, rating, hours, etc.
"""

import time
import re
from typing import Optional
from urllib.parse import quote_plus

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager


class GoogleMapsScraper:
    """Scrapes Google Maps for biryani restaurants near a given location."""

    BASE_URL = "https://www.google.com/maps/search/"

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = self._init_driver()

    # ── Driver Setup ────────────────────────────────────────────────────────

    def _init_driver(self) -> webdriver.Chrome:
        options = Options()
        if self.headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--lang=en-US")
        options.add_argument("--disable-notifications")
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        # Suppress logs
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        options.add_experimental_option("prefs", {"intl.accept_languages": "en,en_US"})

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(30)
        return driver

    def _wait(self, seconds: float = 1.5):
        time.sleep(seconds)

    # ── Main Search ─────────────────────────────────────────────────────────

    def search_biryani_restaurants(
        self,
        location: str = None,
        lat: float = None,
        lng: float = None,
        radius: int = 5000,
        max_results: int = 20,
    ) -> list:
        """Entry point: search Google Maps and return list of restaurant dicts."""
        try:
            if lat and lng:
                query = f"biryani restaurants near {lat},{lng}"
            elif location:
                query = f"biryani restaurants near {location}"
            else:
                query = "biryani restaurants"

            url = f"{self.BASE_URL}{quote_plus(query)}"
            self.driver.get(url)
            self._wait(3)
            self._dismiss_cookies()
            self._wait(2)

            listings = self._collect_listings(max_results)
            restaurants = []
            for url in listings:
                try:
                    data = self._scrape_restaurant_page(url)
                    if data:
                        restaurants.append(data)
                    self._wait(1.5)
                except Exception as e:
                    print(f"  ⚠  Error scraping {url}: {e}")
                    continue

            return restaurants

        except Exception as e:
            print(f"❌ Search failed: {e}")
            return []
        finally:
            self.driver.quit()

    # ── Results Collection ──────────────────────────────────────────────────

    def _dismiss_cookies(self):
        """Try to dismiss Google's cookie consent dialog."""
        try:
            btn = WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, '//button[contains(., "Accept") or contains(., "Reject") or contains(., "I agree")]'))
            )
            btn.click()
            self._wait(1)
        except TimeoutException:
            pass

    def _collect_listings(self, max_results: int) -> list:
        """Scroll through the results panel and collect restaurant page URLs."""
        urls = []
        seen = set()

        try:
            # Wait for the results panel to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[role="feed"], .Nv2PK, .hfpxzc'))
            )
        except TimeoutException:
            print("  ⚠  Results panel did not load in time.")
            return urls

        scroll_attempts = 0
        max_scrolls = 15

        while len(urls) < max_results and scroll_attempts < max_scrolls:
            # Find all result cards
            cards = self.driver.find_elements(By.CSS_SELECTOR, "a.hfpxzc")

            for card in cards:
                try:
                    href = card.get_attribute("href")
                    if href and href not in seen and "/maps/place/" in href:
                        seen.add(href)
                        urls.append(href)
                        if len(urls) >= max_results:
                            break
                except StaleElementReferenceException:
                    continue

            if len(urls) >= max_results:
                break

            # Scroll the sidebar
            try:
                feed = self.driver.find_element(By.CSS_SELECTOR, '[role="feed"]')
                self.driver.execute_script("arguments[0].scrollTop += 800", feed)
            except NoSuchElementException:
                self.driver.execute_script("window.scrollBy(0, 600)")

            self._wait(2)
            scroll_attempts += 1

        return urls[:max_results]

    # ── Individual Restaurant Scraping ──────────────────────────────────────

    def _scrape_restaurant_page(self, url: str) -> Optional[dict]:
        """Navigate to a restaurant page and extract all relevant data."""
        self.driver.get(url)
        self._wait(2.5)

        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
            )
        except TimeoutException:
            return None

        data = {
            "maps_url": url,
            "name": self._get_name(),
            "rating": self._get_rating(),
            "total_reviews": self._get_review_count(),
            "address": self._get_address(),
            "phone": self._get_phone(),
            "website": self._get_website(),
            "opening_hours": self._get_opening_hours(),
            "is_open_now": self._get_is_open_now(),
            "price_range": self._get_price_range(),
            "delivery_available": self._get_service_option("delivery"),
            "dine_in": self._get_service_option("dine-in") or self._get_service_option("dine in"),
            "takeout": self._get_service_option("takeout") or self._get_service_option("take-out"),
            "amenities": self._get_amenities(),
            "about_text": self._get_about_text(),
            "popular_dishes": self._get_popular_dishes(),
            "biryani_types": [],  # Will be filled by AI extractor
            "ai_summary": "",
        }

        return data

    # ── Field Extractors ────────────────────────────────────────────────────

    def _safe_text(self, css: str, attribute: str = None) -> str:
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, css)
            return (el.get_attribute(attribute) if attribute else el.text).strip()
        except NoSuchElementException:
            return ""

    def _safe_text_xpath(self, xpath: str) -> str:
        try:
            el = self.driver.find_element(By.XPATH, xpath)
            return el.text.strip()
        except NoSuchElementException:
            return ""

    def _get_name(self) -> str:
        for sel in ["h1.DUwDvf", "h1.fontHeadlineLarge", "h1"]:
            name = self._safe_text(sel)
            if name:
                return name
        return "Unknown"

    def _get_rating(self):
        for sel in ["div.fontDisplayLarge", "span.MW4etd"]:
            text = self._safe_text(sel)
            if text:
                try:
                    return float(text)
                except ValueError:
                    pass
        # Try aria-label on rating element
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, "span[aria-label*='star']")
            label = el.get_attribute("aria-label") or ""
            match = re.search(r"([\d.]+)", label)
            if match:
                return float(match.group(1))
        except NoSuchElementException:
            pass
        return None

    def _get_review_count(self) -> str:
        for sel in ["span.UY7F9", "button[aria-label*='review']"]:
            try:
                el = self.driver.find_element(By.CSS_SELECTOR, sel)
                text = (el.get_attribute("aria-label") or el.text).strip()
                match = re.search(r"([\d,]+)", text)
                if match:
                    return match.group(1)
            except NoSuchElementException:
                pass
        return "0"

    def _get_address(self) -> str:
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, 'button[data-item-id="address"]')
            return el.get_attribute("aria-label") or el.text.replace("Address:", "").strip()
        except NoSuchElementException:
            pass
        return self._safe_text_xpath('//button[@aria-label[contains(., "Address:")]]')

    def _get_phone(self) -> str:
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, 'button[data-item-id*="phone"]')
            label = el.get_attribute("aria-label") or el.text
            match = re.search(r"[\d\s\+\-\(\)]{7,}", label)
            if match:
                return match.group().strip()
        except NoSuchElementException:
            pass
        return ""

    def _get_website(self) -> str:
        try:
            el = self.driver.find_element(By.CSS_SELECTOR, 'a[data-item-id="authority"]')
            return el.get_attribute("href") or ""
        except NoSuchElementException:
            return ""

    def _get_opening_hours(self) -> list:
        hours = []
        # Click the hours button to expand if needed
        try:
            btn = self.driver.find_element(By.CSS_SELECTOR, '[data-item-id="oh"] button, button[aria-label*="hour"]')
            btn.click()
            self._wait(0.8)
        except (NoSuchElementException, Exception):
            pass

        try:
            rows = self.driver.find_elements(By.CSS_SELECTOR, "table.eK4R0e tr, tr.y0skZc")
            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) >= 2:
                    day = cells[0].text.strip()
                    time_text = cells[1].text.strip()
                    if day and time_text:
                        hours.append(f"{day}: {time_text}")
        except Exception:
            pass

        # Fallback: aria-label on the hours section
        if not hours:
            try:
                section = self.driver.find_element(By.CSS_SELECTOR, '[aria-label*="hour"], [aria-label*="Hour"]')
                label = section.get_attribute("aria-label") or ""
                for line in label.split(";"):
                    line = line.strip()
                    if line:
                        hours.append(line)
            except NoSuchElementException:
                pass

        return hours

    def _get_is_open_now(self) -> Optional[bool]:
        try:
            elements = self.driver.find_elements(By.CSS_SELECTOR, "span.ZDu9vd span, span.o0Svhf")
            for el in elements:
                text = el.text.lower()
                if "open" in text:
                    return True
                if "closed" in text:
                    return False
        except Exception:
            pass
        try:
            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            if "open now" in page_text[:2000]:
                return True
            if "closed" in page_text[:2000]:
                return False
        except Exception:
            pass
        return None

    def _get_price_range(self) -> str:
        try:
            els = self.driver.find_elements(By.CSS_SELECTOR, "span.mgr77e span, span[aria-label*='price']")
            for el in els:
                text = el.text.strip()
                if re.match(r"^[\$€£₹₨·\·]+$", text):
                    return text
        except Exception:
            pass
        return ""

    def _get_service_option(self, option_name: str) -> Optional[bool]:
        """Check if a specific service option (delivery, dine-in, takeout) is available."""
        option_lower = option_name.lower()
        try:
            page_source = self.driver.page_source.lower()
            # Look in the options/amenities section
            sections = self.driver.find_elements(By.CSS_SELECTOR, "div.LTs0Rc, div.E0DTEd, span.RcCsl")
            for section in sections:
                text = section.text.lower()
                if option_lower in text:
                    # Check if there's a checkmark or X nearby
                    aria = section.get_attribute("aria-label") or ""
                    if "no" in aria.lower() or "unavailable" in aria.lower():
                        return False
                    return True
        except Exception:
            pass

        # Broad search in page
        try:
            body = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            idx = body.find(option_lower)
            if idx != -1:
                snippet = body[max(0, idx - 20):idx + 60]
                if "no " + option_lower in snippet or "doesn't offer" in snippet:
                    return False
                return True
        except Exception:
            pass
        return None

    def _get_amenities(self) -> list:
        amenities = []
        try:
            items = self.driver.find_elements(By.CSS_SELECTOR, "div.LTs0Rc, span.RcCsl")
            for item in items:
                text = item.text.strip()
                if text and len(text) < 60:
                    amenities.append(text)
        except Exception:
            pass
        return list(dict.fromkeys(amenities))[:20]  # deduplicate, cap at 20

    def _get_about_text(self) -> str:
        """Get the 'About' section text which may mention biryani types."""
        try:
            # Click the "About" tab
            tabs = self.driver.find_elements(By.CSS_SELECTOR, "button[role='tab']")
            for tab in tabs:
                if "about" in (tab.text or "").lower():
                    tab.click()
                    self._wait(1)
                    break

            about = self.driver.find_element(By.CSS_SELECTOR, "div.PbZDve, div.iP2t7d")
            return about.text.strip()[:500]
        except Exception:
            pass
        return ""

    def _get_popular_dishes(self) -> list:
        """Extract popular/highlighted dishes if shown on the page."""
        dishes = []
        try:
            items = self.driver.find_elements(By.CSS_SELECTOR, "div.m6QErb span.fontBodyMedium, div.Ahnjwc")
            for item in items:
                text = item.text.strip()
                if text and len(text) < 80:
                    dishes.append(text)
        except Exception:
            pass
        return dishes[:10]
