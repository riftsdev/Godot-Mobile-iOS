"""Run against the exported fixture using the desktop 4.5 editor and Chromium."""
import argparse
from contextlib import ExitStack
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
from threading import Thread
import time
from urllib.parse import quote

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("export", type=Path)
parser.add_argument("--godot", required=True, type=Path)
parser.add_argument("--chromium", required=True, type=Path)
args = parser.parse_args()
tests = Path(__file__).parent
with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
    root = Path(tmp)
    project = root / "project"
    shutil.copytree(tests / "runtime", project)
    shutil.copytree(tests / "debugger", project / "addons" / "control")
    with (project / "project.godot").open("a") as config:
        config.write('\n[editor_plugins]\nenabled=PackedStringArray("res://addons/control/plugin.cfg")\n')
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    endpoint = f"ws://127.0.0.1:{port}"
    command = [args.godot.resolve(), "--headless", "--editor", "--path", project, "--debug-server", endpoint, "res://first.tscn"]
    editor = subprocess.Popen(command, env={**os.environ, "XDG_DATA_HOME": tmp})
    def stop_editor():
        editor.terminate()
        editor.wait(timeout=10)
    cleanup.callback(stop_editor)
    for attempt in range(200):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            if editor.poll() is not None:
                raise RuntimeError("Editor exited during startup")
            time.sleep(0.1)
    else:
        raise TimeoutError("Editor debugger did not listen")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=args.export))
    Thread(target=server.serve_forever, daemon=True).start()
    cleanup.callback(server.server_close)
    cleanup.callback(server.shutdown)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium.resolve(), args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page()
        flags = ["--remote-debug", endpoint, "--", "--test-clock"]
        page.goto(f"http://127.0.0.1:{server.server_port}/game.html#" + quote(json.dumps(flags)))
        page.wait_for_function("window.evolutionTicks > 20")
        control = root / "godot/app_userdata/Evolution Runtime Test/control.txt"
        control.write_text("pause")
        page.wait_for_timeout(1000)
        tick = page.evaluate("window.evolutionTicks")
        page.wait_for_timeout(500)
        assert page.evaluate("window.evolutionTicks") == tick, "Physics continued after pause"
        control.write_text("resume")
        page.wait_for_function("(tick) => window.evolutionTicks > tick + 3", arg=tick)
        print(f"PASS: physics paused at {tick}, then advanced to {page.evaluate('window.evolutionTicks')}")
        browser.close()
