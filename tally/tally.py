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
import threading
import time
import socket
import click
from obswebsocket import obsws, events, requests
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from tally.light import TallyLight
from tally.settings import settings, reload_settings
from tally.enums import Color, TallyState
from tally.web import start_server, IDENTIFY_MODE




# ======================================================================================================================
# Tally Controller Class
# ----------------------------------------------------------------------------------------------------------------------
class TallyController:
    """Manages the connection to OBS and the physical tally light, and handles state changes."""

    def __init__(self):
        logging.info("Initializing Tally Controller...")
        logging.info("Current Hostname: %s", socket.gethostname())
        self.state = TallyState.Idle
        self.tally: TallyLight | None = None
        self.client: obsws | None = None
        self._connect()

    def _connect(self):
        """Establishes connections to the Tally Light and OBS."""
        logging.info("Connecting to services...")
        self.tally = TallyLight(settings.tally_device, settings.tally_baudrate)
        self.client = obsws(settings.obs_ip, settings.obs_port, settings.obs_secret)

        self.client.register(self.on_program, events.CurrentProgramSceneChanged)
        self.client.register(self.on_preview, events.CurrentPreviewSceneChanged)
        self.client.connect()

        # Set initial state based on current OBS scenes
        program_scene = self.client.call(requests.GetCurrentProgramScene()).getSceneName()
        try:
            preview_scene = self.client.call(requests.GetCurrentPreviewScene()).getSceneName()
        except Exception:
            preview_scene = None

        if self._is_source_in_scene(settings.obs_source_name, program_scene):
            self.state = TallyState.Program
        elif preview_scene and self._is_source_in_scene(settings.obs_source_name, preview_scene):
            self.state = TallyState.Preview
        else:
            self.state = TallyState.Idle
        logging.info("Initial state read from OBS: %s", self.state)
        self.update()

    def _is_source_in_scene(self, target_source: str, scene_name: str, visited: set | None = None) -> bool:
        """Recursively checks if a target source is present within a scene."""
        if visited is None:
            visited = set()

        # Prevent infinite loops if scenes contain each other recursively
        if scene_name in visited:
            return False
        visited.add(scene_name)

        if scene_name == target_source:
            return True

        if not self.client:
            return False

        try:
            # Fetch the items contained inside this scene/group
            response = self.client.call(requests.GetSceneItemList(sceneName=scene_name))
            items = response.getSceneItems()
            if items:
                for item in items:
                    print(item)
                    source_name = item.get('sourceName') if isinstance(item, dict) else getattr(item, 'sourceName', None)
                    if source_name and self._is_source_in_scene(target_source, source_name, visited):
                        return True
        except Exception:
            # Expected behavior when querying a base source (like a camera) instead of a scene
            pass

        return False


    def disconnect(self):
        """Disconnects from OBS and closes the serial port."""
        logging.info("Disconnecting from services...")
        if self.client:
            self.client.disconnect()
        if self.tally:
            self.tally.close()

    def update(self):
        """Updates the physical tally light based on the current state."""
        if not self.tally:
            return

        # Defer to the identify flash sequence if mode is active
        if IDENTIFY_MODE.is_set():
            return

        match self.state:
            case TallyState.Program:
                self.tally.set_color(Color.Red)
            case TallyState.Preview:
                self.tally.set_color(Color.Green)
            case TallyState.Idle:
                self.tally.set_color(Color.Black)
        logging.info("Tally state updated to %s", self.state.name)

    def on_preview(self, message):
        """Handles the OBS event for a preview scene change."""
        scene = message.getSceneName()

        def process_preview():
            selected = self._is_source_in_scene(settings.obs_source_name, scene)
            logging.debug("Preview scene changed. Monitored source active: %s", selected)

            if self.state == TallyState.Idle and selected:
                self.state = TallyState.Preview
                self.update()
            elif self.state == TallyState.Preview and not selected:
                self.state = TallyState.Idle
                self.update()

        threading.Thread(target=process_preview, daemon=True).start()

    def on_program(self, message):
        """Handles the OBS event for a program scene change."""
        scene = message.getSceneName()

        def process_program():
            selected = self._is_source_in_scene(settings.obs_source_name, scene)
            logging.debug("Program scene changed. Monitored source active: %s", selected)

            if selected:
                self.state = TallyState.Program
                self.update()
            elif self.state == TallyState.Program and self.client:
                # If our scene is no longer on-air, it might have moved to preview
                try:
                    current_preview = self.client.call(requests.GetCurrentPreviewScene()).getSceneName()
                    if self._is_source_in_scene(settings.obs_source_name, current_preview):
                        self.state = TallyState.Preview
                    else:
                        self.state = TallyState.Idle
                except Exception as e:
                    logging.debug("Could not verify preview scene (Studio Mode might be disabled): %s", e)
                    self.state = TallyState.Idle
                self.update()

        threading.Thread(target=process_program, daemon=True).start()




# ======================================================================================================================
# File Watcher for .env
# ----------------------------------------------------------------------------------------------------------------------
RESTART_FLAG = threading.Event()

class EnvFileEventHandler(FileSystemEventHandler):
    """Event handler that sets a flag when the .env file is modified."""
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('.env'):
            logging.warning(".env file modified. Flagging for application restart.")
            RESTART_FLAG.set()




# ======================================================================================================================
# Main Function
# ----------------------------------------------------------------------------------------------------------------------
@click.command()
@click.option('--verbose', '-v', count=True, help='Increase output verbosity (e.g., -v, -vv, -vvv)')
@click.option('--web-port', '-w', type=int, default=None, help='Port to run the HTTP settings interface on. If omitted, the web server is disabled.')
def main(verbose: int, web_port: int | None):
    """Runs the Tally Light service, monitoring OBS and controlling the light."""
    levels = [logging.WARNING, logging.INFO, logging.DEBUG]
    level = levels[min(len(levels) - 1, verbose)]
    logging.basicConfig(level=level, format='%(asctime)s - %(levelname)s - %(message)s')

    # Set up and start the .env file watcher in a background thread
    event_handler = EnvFileEventHandler()
    observer = Observer()
    observer.schedule(event_handler, path='.', recursive=False)
    observer.start()
    logging.info("Started .env file watcher.")

    # Conditionally start the background web server
    if web_port is not None:
        start_server(web_port)

    controller: TallyController | None = None
    was_identifying = False
    identify_blink = False

    try:
        while True:
            if controller is None or RESTART_FLAG.is_set():
                if controller:
                    controller.disconnect()

                RESTART_FLAG.clear()
                reload_settings()

                try:
                    controller = TallyController()
                    logging.info("Controller (re)started successfully.")
                except Exception:
                    logging.exception("Failed to start TallyController. Retrying in 10 seconds...")
                    controller = None  # Ensure controller is None on failure
                    time.sleep(10)
                    continue  # Skip to next loop iteration

            # Handle identify feature blinking (toggles state every 1s loop)
            if IDENTIFY_MODE.is_set():
                was_identifying = True
                identify_blink = not identify_blink
                if controller and controller.tally:
                    if identify_blink:
                        controller.tally.set_color(Color.Cyan)
                    else:
                        controller.tally.set_color(Color.Black)
            elif was_identifying:
                was_identifying = False
                if controller:
                    controller.update()

            time.sleep(1)  # Main loop polling interval
    except KeyboardInterrupt:
        print("\nCtrl+C received. Shutting down.")
    finally:
        if controller:
            controller.disconnect()
        observer.stop()
        observer.join()
        logging.info("Shutdown complete.")




# End of File
