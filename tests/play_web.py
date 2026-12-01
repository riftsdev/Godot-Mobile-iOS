"""Exercise an exported tests/runtime project in Chromium. Requires Playwright."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import quote
import json

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("export", type=Path)
parser.add_argument("--chromium", default="chromium")
parser.add_argument("--cycles", type=int, default=10)
args = parser.parse_args()
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=args.export))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/game.html"
try:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
        for cycle in range(args.cycles):
            context = browser.new_context(has_touch=True)
            # Observe the signal fed to the Web Audio destination without changing its output.
            context.add_init_script("""(() => {
                const connect = AudioNode.prototype.connect;
                const probes = [];
                AudioNode.prototype.connect = function (destination, ...args) {
                    const result = connect.call(this, destination, ...args);
                    if (destination === this.context.destination) {
                        const analyser = this.context.createAnalyser();
                        connect.call(this, analyser);
                        probes.push(analyser);
                    }
                    return result;
                };
                window.evolutionHasAudio = () => probes.some(analyser => {
                    const data = new Float32Array(analyser.fftSize);
                    analyser.getFloatTimeDomainData(data);
                    return data.some(sample => Math.abs(sample) > 0.001);
                });
            })()""")
            page = context.new_page()
            with page.expect_console_message(predicate=lambda m: "EVOLUTION_WAIT_INPUT" in m.text, timeout=45000):
                page.goto(url)
            with page.expect_console_message(predicate=lambda m: "EVOLUTION_TOUCH" in m.text):
                page.touchscreen.tap(100, 100)
            page.wait_for_function("window.evolutionHasAudio()", timeout=10000)
            with page.expect_console_message(predicate=lambda m: "EVOLUTION_RUNTIME_PASS" in m.text):
                page.keyboard.press("Space")
            context.close()
            print(f"Cycle {cycle + 1} passed", flush=True)
        page = browser.new_page()
        selected = quote(json.dumps(["--scene", "res://second.tscn"]))
        with page.expect_console_message(predicate=lambda m: "EVOLUTION_ALTERNATE_SCENE" in m.text):
            page.goto(f"{url}#{selected}")
        print("Selected scene passed", flush=True)
        browser.close()
finally:
    server.shutdown()
    server.server_close()
