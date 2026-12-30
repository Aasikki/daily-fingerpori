import logging
import os
import asyncio
import socket
from datetime import timedelta
import aiohttp
import xml.etree.ElementTree as ET
import re

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    CONF_REFRESH_INTERVAL,
    FILENAME,
    FEED_URL,
    get_user_agent,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["image", "button"]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Helper to perform blocking file write on executor
def _write_bytes(path: str, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)

async def async_setup(hass, config):
    return True

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    # Initialize domain data storage if it doesn't exist
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = {}
    
    # Create coordinator here so both image and button platforms can access it
    image_path = hass.config.path(f"www/{FILENAME}")
    os.makedirs(os.path.dirname(image_path), exist_ok=True)
    user_agent = get_user_agent(hass)

    async def update_image():
        """Download latest comic from RSS feed with timeout.
        If download fails, keep existing file (do not overwrite with empty data)."""
        timeout = aiohttp.ClientTimeout(total=30)
        try:
            async with aiohttp.ClientSession(
                headers={"User-Agent": user_agent}
            ) as session:
                # Fetch the feed once per coordinator refresh.
                try:
                    async with session.get(FEED_URL, timeout=timeout) as resp:
                        if resp.status != 200:
                            _LOGGER.warning("Failed to fetch feed: HTTP %s", resp.status)
                            return None
                        text = await resp.text()
                except (aiohttp.ClientError, asyncio.TimeoutError, socket.gaierror) as err:
                    _LOGGER.warning("Failed to fetch feed: %s", err)
                    return None

                if not text:
                    _LOGGER.debug("Keeping existing image file (no new feed content).")
                    return None

                # Parse feed and find first item
                try:
                    root = ET.fromstring(text)
                except Exception as e:
                    _LOGGER.warning("Failed to parse RSS feed: %s", e)
                    return None

                items = root.findall(".//item")
                if not items:
                    _LOGGER.warning("No items found in RSS feed")
                    return None

                item = items[0]

                # Extract publication date from RSS item
                pub_date_str = None
                pub_date_elem = item.find("pubDate")
                if pub_date_elem is not None and pub_date_elem.text:
                    pub_date_str = pub_date_elem.text

                # Try enclosure tag first
                enclosure = item.find("enclosure")
                img_url = None
                if enclosure is not None and "url" in enclosure.attrib:
                    img_url = enclosure.attrib["url"]
                else:
                    # Fallback: search for an image URL in the item's serialized XML
                    item_xml = ET.tostring(item, encoding="unicode")
                    m = re.search(r'src=["\']([^"\']+\.(?:gif|png|jpe?g))["\']', item_xml, re.IGNORECASE)
                    if m:
                        img_url = m.group(1)

                if not img_url:
                    _LOGGER.warning("No image URL found in latest feed item")
                    return None

                # Download the image once per coordinator refresh.
                try:
                    async with session.get(img_url, timeout=timeout) as resp:
                        if resp.status != 200:
                            _LOGGER.warning("Failed to download image: HTTP %s", resp.status)
                            return None
                        data = await resp.read()
                except (aiohttp.ClientError, asyncio.TimeoutError, socket.gaierror) as err:
                    _LOGGER.warning("Failed to download image: %s", err)
                    return None

                if data:
                    # Write file on executor to avoid blocking the event loop
                    await hass.async_add_executor_job(_write_bytes, image_path, data)
                    _LOGGER.debug("Downloaded Fingerpori comic from feed: %s", img_url)
                    # Return dict with image data and publication date
                    return {
                        "image_data": data,
                        "pub_date": pub_date_str,
                    }
                _LOGGER.debug("Keeping existing image file (download failed).")
        except Exception as e:
            _LOGGER.warning("Failed to download Fingerpori comic: %s", e)
        return None

    interval = get_refresh_interval(entry)
    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="fingerpori_image",
        update_method=update_image,
        update_interval=timedelta(hours=interval),
    )
    await coordinator.async_refresh()
    
    # Store coordinator and image path so platforms can access them
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "image_path": image_path,
    }
    
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the platforms for a config entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False

    hass.data[DOMAIN].pop(entry.entry_id, None)
    return True


def get_refresh_interval(entry):
    # Default to 1 hour if not set
    return entry.options.get(CONF_REFRESH_INTERVAL, 1)