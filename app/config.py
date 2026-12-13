"""App settings. Secrets come from the .env file, never from the code."""
import os

from dotenv import load_dotenv

load_dotenv()  # reads .env in the project folder, if it exists

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
# Optional: without it the app still works and shows a YouTube search link instead of videos
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./weather.db")

# The free OpenWeather forecast covers today plus the next 4 days (5 days in total).
MAX_FORECAST_DAYS = 5

APP_AUTHOR = "Shreyal Marathe"
PM_ACCELERATOR_INFO = (
    "Product Manager Accelerator (PM Accelerator) is a career program that helps "
    "people at every stage, from students looking for their first role to directors "
    "moving into leadership, grow in product management, engineering and AI through "
    "hands-on projects, coaching and a strong community."
)
