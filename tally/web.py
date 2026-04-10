# ======================================================================================================================
#      File:  /tally/web.py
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
"""Simple HTTP server to edit application settings."""

# ======================================================================================================================
# Imports
# ----------------------------------------------------------------------------------------------------------------------
import logging
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

from tally.settings import settings, update_env_file




# ======================================================================================================================
# Template
# ----------------------------------------------------------------------------------------------------------------------
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Tally Light Settings</title>
    <style>
        body {{ font-family: sans-serif; margin: 40px; background-color: #f4f4f9; }}
        .container {{ background: #fff; padding: 20px 40px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); max-width: 400px; }}
        h1 {{ font-size: 24px; color: #333; }}
        label {{ font-weight: bold; font-size: 14px; color: #555; }}
        input {{ margin-top: 5px; margin-bottom: 15px; padding: 8px; width: 100%; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; }}
        input[type="submit"] {{ background: #0056b3; color: white; border: none; cursor: pointer; font-size: 16px; padding: 10px; margin-top: 10px; }}
        input[type="submit"]:hover {{ background: #004494; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Tally Light Settings</h1>
        <form method="POST">
            <label>OBS Scene:</label>
            <input type="text" name="OBS_SCENE" value="{obs_scene}">

            <label>OBS IP:</label>
            <input type="text" name="OBS_IP" value="{obs_ip}">

            <label>OBS Port:</label>
            <input type="number" name="OBS_PORT" value="{obs_port}">

            <label>OBS Secret:</label>
            <input type="password" name="OBS_SECRET" value="{obs_secret}">

            <label>Tally Device:</label>
            <input type="text" name="TALLY_DEVICE" value="{tally_device}">

            <label>Tally Baudrate:</label>
            <input type="number" name="TALLY_BAUDRATE" value="{tally_baudrate}">

            <input type="submit" value="Save Settings">
        </form>
    </div>
</body>
</html>
"""




# ======================================================================================================================
# HTTP Handler
# ----------------------------------------------------------------------------------------------------------------------
class SettingsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        html = HTML_TEMPLATE.format(
            obs_scene=settings.obs_scene,
            obs_ip=settings.obs_ip,
            obs_port=settings.obs_port,
            obs_secret=settings.obs_secret,
            tally_device=settings.tally_device,
            tally_baudrate=settings.tally_baudrate
        )
        self.wfile.write(html.encode('utf-8'))

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length).decode('utf-8')
        fields = urllib.parse.parse_qs(post_data, keep_blank_values=True)

        # Extract the first value for each submitted field and update the .env file
        updates = {k: v[0] for k, v in fields.items()}
        update_env_file(updates)

        # Redirect back to the form
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, format, *args):
        # Suppress noisy standard web requests, or route them through our logger
        logging.debug("Web interface: " + format % args)



# ======================================================================================================================
# Public Functions
# ----------------------------------------------------------------------------------------------------------------------
def start_server(port: int):
    """Starts the HTTP server in a background thread."""
    server = HTTPServer(('0.0.0.0', port), SettingsHandler)
    logging.info("Starting web interface on http://0.0.0.0:%s", port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server




# End of File
