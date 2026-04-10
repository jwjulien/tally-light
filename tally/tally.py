# ======================================================================================================================
#      File:  /tally/tally.py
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
"""Main tally light control logic."""

# ======================================================================================================================
# Imports
# ----------------------------------------------------------------------------------------------------------------------
import time
import enum
from obswebsocket import obsws, events, requests
import serial
import sys

from tally.settings import settings




# ======================================================================================================================
# Global Variables
# ----------------------------------------------------------------------------------------------------------------------
client = obsws(settings.obs_ip, settings.obs_port, settings.obs_secret)
try:
    tally = serial.Serial(settings.tally_device, settings.tally_baudrate, timeout=1)
except serial.SerialException as e:
    print(f"Error opening serial port {settings.tally_device}: {e}", file=sys.stderr)
    sys.exit(1)

class TallyState(enum.Enum):
  Idle = 'idle'
  Preview = 'preview'
  Program = 'program'

state = TallyState.Idle




# ======================================================================================================================
# Helper Functions
# ----------------------------------------------------------------------------------------------------------------------
def update():
  match state:
    case TallyState.Program:
      cmd = 'R'
    case TallyState.Preview:
      cmd = 'G'
    case TallyState.Idle:
      cmd = 'K'
  tally.write(bytes(cmd, 'utf-8'))


# ----------------------------------------------------------------------------------------------------------------------
def on_preview(message):
  scene = message.getSceneName()
  selected = scene == settings.obs_scene
#  print(f"Preview: {selected}")
  global state
  if state == TallyState.Idle and selected:
    state = TallyState.Preview
    update()
  elif state == TallyState.Preview and not selected:
    state = TallyState.Idle
    update()


# ----------------------------------------------------------------------------------------------------------------------
def on_program(message):
  scene = message.getSceneName()
  selected = scene == settings.obs_scene
#  print(f"Program: {selected}")
  global state
  if selected:
    state = TallyState.Program
    update()
  elif state == TallyState.Program:
    state = TallyState.Preview
    update()




# ======================================================================================================================
# Main Function
# ----------------------------------------------------------------------------------------------------------------------
def main():
    client.register(on_program, events.CurrentProgramSceneChanged)
    client.register(on_preview, events.CurrentPreviewSceneChanged)
    client.connect()

    if client.call(requests.GetCurrentProgramScene()).getSceneName() == settings.obs_scene:
        state = TallyState.Program
    elif client.call(requests.GetCurrentPreviewScene()).getSceneName() == settings.obs_scene:
        state = TallyState.Preview
    else:
        state = TallyState.Idle
    print('Read state:', state)

    update()

    print('Initialization complete')
    print('Looping... (ctrl+c to exit)')

    try:
        while True:
            time.sleep(5)
        #    print(state)
    except KeyboardInterrupt:
        pass




# End of File
