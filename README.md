# 🍛 Biryani Hunter AI Agent

An intelligent Python agent that scrapes **Google Maps** for nearby biryani restaurants and extracts:
- 🕐 **Opening hours** (full weekly schedule)
- 🍛 **Biryani types available** (Chicken, Mutton, Sindhi, Dum, etc.)
- 🚴 **Delivery options** (Foodpanda, Bykea, Cheetay, in-house delivery)
- 🪑 **Dine-in / Takeout** availability
- ⭐ **Ratings & reviews**
- 📞 **Contact info & address**

Uses **Selenium** for scraping (no Google API key needed!) and **Claude AI** for intelligent data extraction.

---

## 📦 Installation

### 1. Clone / Download the project
```bash
cd biryani_agent
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Install Google Chrome
Make sure **Google Chrome** is installed on your system. `webdriver-manager` will automatically download the matching ChromeDriver.

- **Ubuntu/Debian:**
  ```bash
  sudo apt-get install google-chrome-stable
  ```
- **Windows/Mac:** Download from [https://www.google.com/chrome/](https://www.google.com/chrome/)

### 4. Set your Anthropic API key *(optional but recommended)*
```bash
# Linux / Mac
export ANTHROPIC_API_KEY="your-api-key-here"

# Windows (Command Prompt)
set ANTHROPIC_API_KEY=your-api-key-here

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY = "your-api-key-here"
```
> Without the API key, the agent still works using rule-based extraction — it just won't generate AI summaries or extract biryani types from unstructured text.

---

## 🚀 Usage

### Basic — search by city name
```bash
python agent.py --location "Hyderabad, Sindh, Pakistan"
```

### By GPS coordinates
```bash
python agent.py --lat 25.3960 --lng 68.3578 --radius 3000
```

### More options
```bash
# Search Karachi, limit to 10 results, save as JSON only
python agent.py --location "Karachi, Pakistan" --max 10 --output json

# Show the Chrome browser window while scraping
python agent.py --location "Lahore, Pakistan" --visible

# Skip AI extraction (faster)
python agent.py --location "Islamabad" --no-ai

# Increase search radius to 10km
python agent.py --location "Peshawar" --radius 10000 --max 30
```

### All options
```
--location, -l    City or address to search near (e.g. 'Hyderabad, Pakistan')
--lat             Latitude coordinate
--lng             Longitude coordinate
--radius, -r      Search radius in meters (default: 5000)
--max, -m         Max restaurants to scrape (default: 20)
--output, -o      Output format: json | csv | both (default: both)
--no-ai           Disable Claude AI extraction
--visible         Show browser (non-headless mode, useful for debugging)
```

---

## 📊 Output

Results are saved to timestamped files in the current directory:

| File | Contents |
|------|----------|
| `biryani_results_YYYYMMDD_HHMMSS.json` | Full structured data per restaurant |
| `biryani_results_YYYYMMDD_HHMMSS.csv` | Flat table, easy to open in Excel |

### JSON Structure
```json
{
  "name": "Al-Wahab Biryani",
  "rating": 4.3,
  "total_reviews": "1,200",
  "address": "Auto Bhan Road, Hyderabad, Sindh",
  "phone": "+92 300 1234567",
  "website": "",
  "opening_hours": [
    "Monday: 11:00 AM – 11:00 PM",
    "Tuesday: 11:00 AM – 11:00 PM",
    ...
  ],
  "is_open_now": true,
  "price_range": "₨",
  "delivery_available": true,
  "dine_in": true,
  "takeout": true,
  "delivery_platforms": ["Foodpanda", "Bykea"],
  "biryani_types": [
    "Chicken Biryani",
    "Mutton Biryani",
    "Sindhi Biryani",
    "Beef Biryani"
  ],
  "ai_summary": "A popular Hyderabad spot known for authentic Sindhi biryani...",
  "maps_url": "https://www.google.com/maps/place/..."
}
```

---

## 🏗️ Project Structure

```
biryani_agent/
├── agent.py          # Main entry point — orchestrates the agent
├── scraper.py        # Selenium-based Google Maps scraper
├── extractor.py      # Claude AI extractor for biryani types & delivery
├── requirements.txt  # Python dependencies
└── README.md         # This file
```

---

## ⚙️ How It Works

```
User runs agent.py
       │
       ▼
GoogleMapsScraper (scraper.py)
  └── Opens Chrome via Selenium
  └── Searches "biryani restaurants near <location>"
  └── Scrolls results panel → collects restaurant URLs
  └── Visits each restaurant page
  └── Extracts: name, rating, address, phone, hours,
               service options, amenities, popular dishes
       │
       ▼
BiryaniDataExtractor (extractor.py)
  └── Rule-based: keyword matching for biryani types & delivery
  └── AI-based (Claude): sends scraped text → gets structured JSON back
       │
       ▼
Results displayed in terminal table + saved to JSON & CSV
```

---

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| `ChromeDriver not found` | Run `pip install webdriver-manager --upgrade` |
| `No restaurants found` | Try `--visible` to see what's happening in the browser |
| `Timeout errors` | Google Maps loaded slowly — try again or reduce `--max` |
| `AI extraction not working` | Check `ANTHROPIC_API_KEY` is set correctly |
| `Empty biryani types` | Remove `--no-ai` and set your API key for best results |

---

## 📝 Notes

- **Rate limiting**: The scraper uses intentional delays to avoid triggering Google's bot detection.
- **Google Maps layout changes**: Google occasionally updates their HTML structure. If scraping breaks, the CSS selectors in `scraper.py` may need updating.
- **Headless mode**: Default is headless (no visible browser). Use `--visible` for debugging.
- **Language**: Results are in English (the scraper sets `lang=en-US`).

---

## 📄 License
MIT — free to use and modify.
