# AI Price Project

An advanced, AI-powered e-commerce pricing engine and product analytics platform built with **Django**. The platform implements automated product tracking and uses generative models to analyze product pricing relative to market configurations.

## Features & Integration
- **OpenAI Price Evaluation:** Integrates OpenAI's API to analyze product price structures against raw pricing tables in real-time.
- **Dynamic Crawling Engine:** Utilizes automated browser tasks (Playwright browser sessions) to extract local market product pricing.
- **Comprehensive Apps:** Includes modular applications for `blog`, `order`, `product`, `polls`, `dashboard`, `contact`, and `site_setting`.
- **Fa-IR Ready:** Standard configurations structured for regional localization parameters (`fa-ir` and `Asia/Tehran`).

## Technical Architecture
- **Backend Framework:** Django 6.x
- **UI Components:** Customized templates with CKEditor integration and Sorl thumbnails.
- **Asynchronous Scraping:** Embedded Playwright session management.
- **Secrets Management:** Integrated `dotenv` pattern separating local variables.

## Setup Instructions

1. Clone and navigate to the project directory.
2. Initialize and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
Install dependencies:
pip install -r requirements.txt
cp .env.example .env
Apply database migrations:
python manage.py migrate
Run the local development server:
python manage.py runserver
