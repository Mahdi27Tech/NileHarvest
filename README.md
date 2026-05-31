# NileHarvest UG - Uganda Agricultural Platform

## Features
- Star ratings & reviews on products
- District-based market filtering (135 Uganda districts)
- Image uploads for posts, products, avatars
- Buyer-seller direct chat with auto-polling
- 30-day crop price trend charts (Chart.js)
- Live weather via OpenWeatherMap API (demo fallback)
- Community feed with likes & comments
- AI agricultural advisor
- Vet expert directory
- Open access - no account required

## Quick Start - Termux

    pkg update && pkg install python -y
    cd nileharvest
    pip install flask werkzeug requests
    python app.py
    # Open http://localhost:5000

## Quick Start - PythonAnywhere

1. Upload nileharvest folder via Files tab
2. Bash console: pip3 install --user flask werkzeug requests
3. Web tab > Manual config > Python 3.10
4. Source code: /home/USERNAME/nileharvest
5. Edit WSGI file: from app import app as application
6. Set env var SECRET_KEY in Web tab
7. Click Reload

## Live Weather (optional)
Get free API key at openweathermap.org
Set env var: export WEATHER_KEY=your_key_here
Without it, realistic demo data is used automatically.

## Demo Accounts
okello@demo.ug / demo123 (Farmer)
nakato@demo.ug / demo123 (Vet)
nalubega@demo.ug / demo123 (Gardener)
Or use Guest Access - no account needed.

## Structure
app.py - Main Flask application
templates/ - All HTML pages
static/uploads/ - User uploaded images
instance/db.json - JSON database (auto-created)
wsgi.py - PythonAnywhere entry point
