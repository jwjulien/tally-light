# ======================================================================================================================
#      File:  /tally/light.py
#   Project:  Tally Light
#    Author:  Jared Julien <jaredjulien@exsystems.net>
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
"""Interface to the physical tally over basic serial interface."""

# ======================================================================================================================
# Imports
# ----------------------------------------------------------------------------------------------------------------------
import logging

import serial
import sys

from tally.types import Color




# ======================================================================================================================
# Tally Light Class
# ----------------------------------------------------------------------------------------------------------------------
class TallyLight:
    """Wrapper for the physical tally light serial connection."""
    def __init__(self, device: str, baudrate: int):
        try:
            self._serial = serial.Serial(device, baudrate, timeout=1)
        except serial.SerialException as e:
            logging.exception(f"Error opening serial port")
            raise e


# ----------------------------------------------------------------------------------------------------------------------
    def close(self):
        """Closes the serial port connection."""
        if self._serial and self._serial.is_open:
            logging.info("Closing serial port %s", self._serial.port)
            self._serial.close()

# ----------------------------------------------------------------------------------------------------------------------
    def set_color(self, color: Color):
        """Set the tally light to a predefined simple color."""
        self._serial.write(bytes(color.value, 'utf-8'))


# ----------------------------------------------------------------------------------------------------------------------
    def set_hex_color(self, hex_color: str):
        """Set the tally light to a specific RGB hex color (e.g., #FF0000)."""
        if not hex_color.startswith('#') or len(hex_color) != 7:
            raise ValueError("Hex color must be in the format #RRGGBB")
        self._serial.write(bytes(hex_color, 'utf-8'))




# End of File
