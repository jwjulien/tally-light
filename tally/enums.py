# ======================================================================================================================
#      File:  /tally/enums.py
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
"""Shared data types for the application."""

# ======================================================================================================================
# Imports
# ----------------------------------------------------------------------------------------------------------------------
import enum




# ======================================================================================================================
# Enumerations
# ----------------------------------------------------------------------------------------------------------------------
class TallyState(enum.Enum):
    Init = 'init'
    Idle = 'idle'
    Preview = 'preview'
    Program = 'program'



# ----------------------------------------------------------------------------------------------------------------------
class Color(enum.Enum):
    Red = 'R'
    Orange = 'O'
    Yellow = 'Y'
    Green = 'G'
    Blue = 'B'
    Cyan = 'C'
    Magenta = 'M'
    Black = 'K'




# End of File
