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
import socket
import ipaddress
import concurrent.futures
import serial.tools.list_ports
from http.server import BaseHTTPRequestHandler, HTTPServer

from tally.settings import settings, update_env_file

IDENTIFY_MODE = threading.Event()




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
        .header-row {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }}
        h1 {{ font-size: 24px; color: #333; margin: 0; }}
        label {{ font-weight: bold; font-size: 14px; color: #555; }}
        input {{ margin-top: 5px; margin-bottom: 15px; padding: 8px; width: 100%; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; }}
        input[type="submit"] {{ background: #0056b3; color: white; border: none; cursor: pointer; font-size: 16px; padding: 10px; margin-top: 10px; }}
        input[type="submit"]:hover {{ background: #004494; }}
        .btn-identify {{ background: {identify_color} !important; margin: 0 !important; width: auto !important; padding: 6px 12px !important; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header-row">
            <h1>Tally Light</h1>
            <form method="POST" action="/identify" style="margin: 0;">
                <input type="submit" class="btn-identify" value="{identify_text}">
            </form>
        </div>
        <form method="POST" action="/">
            <label>OBS Scene:</label>
            <input type="text" name="OBS_SOURCE_NAME" value="{obs_source_name}">

            <label>OBS IP:</label>
            <input type="text" name="OBS_IP" value="{obs_ip}" list="obs-ips">
            <datalist id="obs-ips">
                {ip_options}
            </datalist>

            <label>OBS Port:</label>
            <input type="number" name="OBS_PORT" value="{obs_port}">

            <label>OBS Secret:</label>
            <input type="password" name="OBS_SECRET" value="{obs_secret}">

            <label>Tally Device:</label>
            <input type="text" name="TALLY_DEVICE" value="{tally_device}" list="tally-devices">
            <datalist id="tally-devices">
                {device_options}
            </datalist>

            <label>Tally Baudrate:</label>
            <input type="number" name="TALLY_BAUDRATE" value="{tally_baudrate}">

            <input type="submit" value="Save Settings">
        </form>
    </div>
</body>
</html>
"""




# ======================================================================================================================
# Network Discovery
# ----------------------------------------------------------------------------------------------------------------------
def get_local_ip():
    """Finds the primary local IP address of this machine."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

def scan_ip(ip, port):
    """Attempts a quick socket connection to determine if a port is open."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.05)  # Fast timeout for local network
            if s.connect_ex((str(ip), port)) == 0:
                return str(ip)
    except Exception:
        pass
    return None

def discover_obs_ips(port):
    """Scans the local /24 subnet for open ports matching the OBS websocket."""
    local_ip = get_local_ip()
    if local_ip == '127.0.0.1':
        return []

    try:
        network = ipaddress.IPv4Network(f"{local_ip}/24", strict=False)
    except ValueError:
        return []

    logging.debug("Scanning local subnet %s for OBS instances on port %s...", network, port)
    discovered = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=200) as executor:
        futures = [executor.submit(scan_ip, ip, port) for ip in network.hosts()]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result:
                discovered.append(result)
    return discovered


# ----------------------------------------------------------------------------------------------------------------------
def discover_serial_ports():
    """Returns a list of available serial ports on the host machine."""
    return [port.device for port in serial.tools.list_ports.comports()]


# ======================================================================================================================
# HTTP Handler
# ----------------------------------------------------------------------------------------------------------------------
class SettingsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        # Scan network and build combobox options
        discovered_ips = discover_obs_ips(settings.obs_port)
        ip_options = "\n                ".join(f'<option value="{ip}">' for ip in discovered_ips)

        # Scan local hardware for serial ports
        discovered_ports = discover_serial_ports()
        device_options = "\n                ".join(f'<option value="{port}">' for port in discovered_ports)

        identify_text = "Stop Identifying" if IDENTIFY_MODE.is_set() else "Identify Device"
        identify_color = "#dc3545" if IDENTIFY_MODE.is_set() else "#28a745"

        html = HTML_TEMPLATE.format(
            identify_text=identify_text,
            identify_color=identify_color,
            obs_source_name=settings.obs_source_name,
            obs_ip=settings.obs_ip,
            obs_port=settings.obs_port,
            obs_secret=settings.obs_secret,
            tally_device=settings.tally_device,
            tally_baudrate=settings.tally_baudrate,
            ip_options=ip_options,
            device_options=device_options
        )
        self.wfile.write(html.encode('utf-8'))

    def do_POST(self):
        if self.path == '/identify':
            if IDENTIFY_MODE.is_set():
                IDENTIFY_MODE.clear()
                logging.info("Identify mode disabled.")
            else:
                IDENTIFY_MODE.set()
                logging.info("Identify mode enabled.")
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()
            return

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
