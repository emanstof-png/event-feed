#!/bin/bash
# Installs the browser for methods 6 and 7 (headless Chromium through Playwright). Safe to run twice.
# usage: bash setup_browser.sh     prints "browser ready" when a test launch works.
pip install -q playwright
python3 -m playwright install --only-shell chromium
sudo -n python3 -m playwright install-deps chromium > /dev/null
python3 -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    p.chromium.launch(headless=True).close()
print('browser ready')
"
