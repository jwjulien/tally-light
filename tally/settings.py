# ======================================================================================================================
#      File:  /tally/settings.py
#   Project:  Tally Light
#    Author:  Jared Julien <jaredjulien@gmail.com>
# Copyright:  (c) 2026 Jared Julien, eX Systems
# ---------------------------------------------------------------------------------------------------------------------
# Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
# documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
# rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
# permit persons to whom the Software is furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
# Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
# WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS
# OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
# OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
# ----------------------------------------------------------------------------------------------------------------------
"""Configuration settings for the Tally Light application."""

# ======================================================================================================================
# Imports
# ----------------------------------------------------------------------------------------------------------------------
from pydantic_settings import BaseSettings, SettingsConfigDict
import logging
import dotenv




# ======================================================================================================================
# Settings Class
# ----------------------------------------------------------------------------------------------------------------------
class Settings(BaseSettings):
    """Defines application configuration settings that can be loaded from a .env file."""
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    # OBS Websocket Configuration
    obs_source_name: str
    obs_ip: str
    obs_port: int = 4455
    obs_secret: str

    # Tally Light Serial Device Configuration
    tally_device: str = '/dev/ttyUSB0'
    tally_baudrate: int = 115200




# ======================================================================================================================
# Settings Singleton
# ----------------------------------------------------------------------------------------------------------------------
settings = Settings()  # type: ignore


# ----------------------------------------------------------------------------------------------------------------------
def reload_settings():
    """Reloads settings from the .env file by updating the global settings object in-place."""
    logging.info("Reloading settings from .env file...")
    try:
        new_settings = Settings()  # type: ignore
        for field in Settings.model_fields:
            setattr(settings, field, getattr(new_settings, field))
    except Exception:
        logging.exception("Failed to reload settings. Keeping previous settings.")


# ----------------------------------------------------------------------------------------------------------------------
def update_env_file(updates: dict):
    """Updates the given key-value pairs in the .env file."""
    logging.info("Saving updated settings to .env file...")
    for key, value in updates.items():
        dotenv.set_key('.env', key, value)
    reload_settings()





# End of File
