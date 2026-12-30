from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_loaded_integration

DOMAIN = "daily_fingerpori"
DEFAULT_NAME = "Daily Fingerpori"
FILENAME = "fingerpori_latest.gif"

# New: RSS feed URL to read the latest comic from
FEED_URL = "https://darkball.net/rssfeeds/fingerpori/"

# Config key for refresh interval (hours) - use a stable key for translations
CONF_REFRESH_INTERVAL = "refresh_interval"


def get_user_agent(hass: HomeAssistant) -> str:
    """Return a descriptive user agent with the installed integration version."""
    version = async_get_loaded_integration(hass, DOMAIN).version
    return f"ha-daily-fingerpori/{version}"
