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
import logging
import time
import click
from obswebsocket import obsws, events, requests

from tally.light import TallyLight
from tally.settings import settings
from tally.types import Color, TallyState




# ======================================================================================================================
# Global Variables
# ----------------------------------------------------------------------------------------------------------------------
client = obsws(settings.obs_ip, settings.obs_port, settings.obs_secret)
tally = TallyLight(settings.tally_device, settings.tally_baudrate)
state = TallyState.Idle




# ======================================================================================================================
# Helper Functions
# ----------------------------------------------------------------------------------------------------------------------
def update():
    match state:
        case TallyState.Program:
            tally.set_color(Color.Red)
        case TallyState.Preview:
            tally.set_color(Color.Green)
        case TallyState.Idle:
            tally.set_color(Color.Black)


# ----------------------------------------------------------------------------------------------------------------------
def on_preview(message):
    scene = message.getSceneName()
    selected = scene == settings.obs_scene
    logging.debug("Preview: %s", selected)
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
    logging.debug("Program: %s", selected)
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
@click.command()
@click.option('--verbose', '-v', count=True, help='Increase output verbosity (e.g., -v, -vv, -vvv)')
def main(verbose: int):
    levels = [logging.WARNING, logging.INFO, logging.DEBUG]
    level = levels[min(len(levels) - 1, verbose)]
    logging.basicConfig(level=level)

    print('Initializing...')

    client.register(on_program, events.CurrentProgramSceneChanged)
    client.register(on_preview, events.CurrentPreviewSceneChanged)
    client.connect()

    global state
    if client.call(requests.GetCurrentProgramScene()).getSceneName() == settings.obs_scene:
        state = TallyState.Program
    elif client.call(requests.GetCurrentPreviewScene()).getSceneName() == settings.obs_scene:
        state = TallyState.Preview
    else:
        state = TallyState.Idle
    logging.info("Read state: %s", state)

    update()

    print('Initialization complete')
    print('Looping... (ctrl+c to exit)')

    try:
        while True:
            time.sleep(5)
            logging.debug("Current state: %s", state)
    except KeyboardInterrupt:
        pass




# End of File
