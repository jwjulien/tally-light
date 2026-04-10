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

from tally.enums import Color




# ======================================================================================================================
# Tally Light Class
# ----------------------------------------------------------------------------------------------------------------------
class TallyLight:
    """Wrapper for the physical tally light serial connection."""
    def __init__(self, device: str, baudrate: int):
        self.device = device
        self.baudrate = baudrate
        self._serial = None
        self.connect()


# ----------------------------------------------------------------------------------------------------------------------
    def connect(self):
        """Attempts to establish the serial connection."""
        if self._serial and self._serial.is_open:
            return True
        try:
            self._serial = serial.Serial(self.device, self.baudrate, timeout=1)
            logging.info("Connected to tally light on %s", self.device)
            return True
        except serial.SerialException as e:
            logging.debug("Could not connect to tally light on %s: %s", self.device, e)
            self._serial = None
            return False


# ----------------------------------------------------------------------------------------------------------------------
    def close(self):
        """Closes the serial port connection."""
        if self._serial and self._serial.is_open:
            logging.info("Closing serial port %s", self.device)
            try:
                self._serial.close()
            except serial.SerialException:
                pass
        self._serial = None

# ----------------------------------------------------------------------------------------------------------------------
    def _write(self, data: bytes):
        """Helper to safely write to the serial port, handling disconnects."""
        if not self.connect():
            return
        try:
            self._serial.write(data)
        except serial.SerialException as e:
            logging.warning("Lost connection to tally light on %s: %s", self.device, e)
            self.close()

# ----------------------------------------------------------------------------------------------------------------------
    def set_color(self, color: Color):
        """Set the tally light to a predefined simple color."""
        self._write(bytes(color.value, 'utf-8'))


# ----------------------------------------------------------------------------------------------------------------------
    def set_hex_color(self, hex_color: str):
        """Set the tally light to a specific RGB hex color (e.g., #FF0000)."""
        if not hex_color.startswith('#') or len(hex_color) != 7:
            raise ValueError("Hex color must be in the format #RRGGBB")
        self._write(bytes(hex_color, 'utf-8'))




# End of File
