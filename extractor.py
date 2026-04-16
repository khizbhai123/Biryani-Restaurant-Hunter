"""
extractor.py — AI-Powered Data Extractor
==========================================
Uses the Anthropic Claude API to intelligently extract:
  - Types of biryani available (chicken, mutton, beef, prawn, veg, etc.)
  - Delivery options (Bykea, Foodpanda, DineIn, etc.)
  - AI-generated one-line summary of the restaurant

This enriches the raw Selenium-scraped data with structured intelligence.
"""

import os
import json
import re
import anthropic
from typing import Optional


class BiryaniDataExtractor:
    """Uses Claude AI to extract structured biryani data from raw scraped text."""

    BIRYANI_KEYWORDS = [
        "chicken biryani", "mutton biryani", "beef biryani", "prawn biryani",
        "fish biryani", "vegetable biryani", "veg biryani", "mixed biryani",
        "dum biryani", "hyderabadi biryani", "sindhi biryani", "karachi biryani",
        "lahori biryani", "memoni biryani", "bombay biryani", "special biryani",
        "family biryani", "pulao", "tikka biryani", "seekh biryani",
        "egg biryani", "kofta biryani", "brain biryani", "quail biryani",
    ]

    DELIVERY_PLATFORMS = [
        "foodpanda", "bykea", "cheetay", "hungerstation", "talabat",
        "uber eats", "zomato", "deliveroo", "online delivery", "home delivery",
        "delivery available", "delivers to your door",
    ]

    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            print("⚠  ANTHROPIC_API_KEY not set. Using rule-based extraction only.")
            self.client = None
        else:
            self.client = anthropic.Anthropic(api_key=api_key)

    # ── Public Entry Point ──────────────────────────────────────────────────

    def extract(self, restaurant: dict) -> dict:
        """Enrich a restaurant dict with AI-extracted biryani types and summary."""
        # First pass: rule-based (fast, no API cost)
        restaurant = self._rule_based_extraction(restaurant)

        # Second pass: AI enrichment (if API key available and data is insufficient)
        if self.client and not restaurant.get("biryani_types"):
            restaurant = self._ai_extraction(restaurant)

        return restaurant

    # ── Rule-Based Extraction ───────────────────────────────────────────────

    def _rule_based_extraction(self, restaurant: dict) -> dict:
        """Extract biryani types and delivery info using keyword matching."""
        # Combine all text fields
        all_text = " ".join([
            restaurant.get("name", ""),
            restaurant.get("about_text", ""),
            " ".join(restaurant.get("popular_dishes", [])),
            " ".join(restaurant.get("amenities", [])),
        ]).lower()

        # Extract biryani types
        found_types = []
        for kw in self.BIRYANI_KEYWORDS:
            if kw in all_text:
                found_types.append(kw.title())
        restaurant["biryani_types"] = list(dict.fromkeys(found_types))  # deduplicate

        # Delivery platforms
        delivery_platforms = []
        for platform in self.DELIVERY_PLATFORMS:
            if platform in all_text:
                delivery_platforms.append(platform.title())
        if delivery_platforms:
            restaurant["delivery_platforms"] = delivery_platforms
            restaurant["delivery_available"] = True

        # Override open/closed from amenities
        for amenity in restaurant.get("amenities", []):
            a = amenity.lower()
            if "dine" in a and "in" in a:
                restaurant["dine_in"] = True
            if "takeout" in a or "take-out" in a or "takeaway" in a:
                restaurant["takeout"] = True
            if "delivery" in a:
                restaurant["delivery_available"] = True
            if "no delivery" in a:
                restaurant["delivery_available"] = False

        return restaurant

    # ── AI Extraction ───────────────────────────────────────────────────────

    def _ai_extraction(self, restaurant: dict) -> dict:
        """Use Claude to intelligently extract structured info from messy text."""
        prompt = self._build_prompt(restaurant)

        try:
            message = self.client.messages.create(
                model="claude-opus-4-5",
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )

            response_text = message.content[0].text.strip()
            parsed = self._parse_ai_response(response_text)
            restaurant.update(parsed)

        except Exception as e:
            print(f"  ⚠  AI extraction failed for '{restaurant.get('name', '?')}': {e}")

        return restaurant

    def _build_prompt(self, restaurant: dict) -> str:
        """Build the extraction prompt for Claude."""
        name = restaurant.get("name", "Unknown")
        about = restaurant.get("about_text", "")
        dishes = restaurant.get("popular_dishes", [])
        amenities = restaurant.get("amenities", [])
        hours = restaurant.get("opening_hours", [])

        context = f"""
Restaurant Name: {name}
About: {about}
Popular Dishes: {', '.join(dishes) if dishes else 'Not listed'}
Amenities/Options: {', '.join(amenities) if amenities else 'Not listed'}
Opening Hours: {', '.join(hours) if hours else 'Not listed'}
Delivery Available (scraped): {restaurant.get('delivery_available', 'Unknown')}
Dine-In (scraped): {restaurant.get('dine_in', 'Unknown')}
Takeout (scraped): {restaurant.get('takeout', 'Unknown')}
        """.strip()

        return f"""You are a restaurant data extractor specializing in South Asian biryani restaurants.

Given this restaurant information, extract the following in valid JSON format ONLY (no extra text):

{{
  "biryani_types": ["list of biryani types available, e.g. Chicken Biryani, Mutton Biryani"],
  "delivery_available": true/false/null,
  "dine_in": true/false/null,
  "takeout": true/false/null,
  "delivery_platforms": ["list of delivery apps/platforms if mentioned"],
  "ai_summary": "One sentence describing this biryani restaurant's specialty and key offerings"
}}

Rules:
- biryani_types: Only include if there's evidence. Use null if unknown.
- delivery_available: true if ANY delivery option mentioned; false if explicitly no delivery; null if unknown
- ai_summary: Be specific and mention the standout biryani types if known
- Return ONLY valid JSON, nothing else

Restaurant Data:
{context}"""

    def _parse_ai_response(self, text: str) -> dict:
        """Parse JSON from Claude's response."""
        try:
            # Strip markdown code fences if present
            clean = re.sub(r"```(?:json)?|```", "", text).strip()
            return json.loads(clean)
        except json.JSONDecodeError:
            # Try to extract JSON object via regex
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
        return {}
