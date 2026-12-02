"""Shared fixtures: a real Chromium, the app served from this folder, and helpers.

The app is served by intercepting requests to https://mipista.test/, so no
web server is needed. Service workers are blocked so every test sees the
files on disk; Google Fonts requests get an empty stylesheet.
"""
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import sync_playwright

from fakegithub import FakeGitHub

ROOT = Path(__file__).resolve().parent.parent
VIDEO = str(Path(__file__).resolve().parent / 'fixtures' / 'clase-prueba.mp4')
URL = 'https://mipista.test/'
PHONE = {'viewport': {'width': 360, 'height': 740}, 'is_mobile': True, 'has_touch': True}
DESKTOP = {'viewport': {'width': 1200, 'height': 800}}


def _serve(route):
    path = urlparse(route.request.url).path
    f = ROOT / (path.lstrip('/') or 'index.html')
    if f.is_file():
        route.fulfill(path=str(f), content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
    else:
        route.fulfill(status=404, body='')


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        yield b
        b.close()


class App:
    """One device: a browser profile with its own storage, showing the app."""

    def __init__(self, browser, github=None, device=PHONE):
        self.ctx = browser.new_context(service_workers='block', accept_downloads=True, **device)
        self.ctx.route('https://mipista.test/**', _serve)
        self.ctx.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
        if github:
            self.ctx.route('https://api.github.com/**', github.handle)
        self.errors = []
        self.page = self.ctx.new_page()
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.goto(URL)
        self.page.wait_for_selector('#steps')
        self.page.wait_for_function("document.querySelector('#syncMsg').textContent!==''")  # app finished starting

    # ---- reading the screen ----
    def steps(self):
        """Step names in the current tab, as shown in the list."""
        return self.page.locator('#steps .go b').all_inner_texts()

    def clip_counts(self):
        out = {}
        for row in self.page.locator('#steps .go').all():
            out[row.locator('b').inner_text()] = int(row.locator('small').inner_text().split()[0])
        return out

    def video(self, prop):
        return self.page.evaluate(f"document.querySelector('#vid').{prop}")

    def seek_video(self, seconds):
        self.page.evaluate(f"document.querySelector('#vid').currentTime={seconds}")
        self.page.wait_for_function(f"Math.abs(document.querySelector('#vid').currentTime-{seconds})<0.05")

    # ---- actions ----
    def tab(self, style):
        self.page.click(f'.tabs [data-s={style}]')

    def toggle_edit(self):
        self.page.click('#editBtn')

    def add_video(self, path=VIDEO):
        """Enter the editor if needed and add a video; the marking panel opens."""
        if not self.page.evaluate("document.body.classList.contains('editing')"):
            self.toggle_edit()
        self.page.set_input_files('#file', path)
        self.page.wait_for_selector('#markp:not([hidden])')
        self.page.wait_for_function("document.querySelector('#vid').readyState>=1")

    def mark(self, start, end, name):
        self.seek_video(start)
        self.page.click('#setA')
        self.seek_video(end)
        self.page.click('#setB')
        self.page.fill('#mkName', name)
        self.page.click('#mkSave')
        self.page.wait_for_function("document.querySelector('#mkMsg').textContent.startsWith('Guardado')")

    def back_to_steps(self):
        if self.page.evaluate("document.body.classList.contains('editing')"):
            self.toggle_edit()
        self.page.wait_for_selector('#stepsSec', state='visible')

    def connect_github(self, token='test-token'):
        if not self.page.evaluate("document.body.classList.contains('editing')"):
            self.toggle_edit()
        if self.page.evaluate("document.body.classList.contains('marking')"):
            self.page.click('#mkDone')
        self.page.fill('#ghToken', token)
        self.page.click('#ghGo')

    def wait_synced(self, timeout=15000):
        self.page.wait_for_function(
            "document.querySelector('#syncMsg').textContent.startsWith('Sincronizado')", timeout=timeout)

    def sync_now(self):
        self.page.evaluate("document.querySelector('#syncMsg').textContent=''")
        self.page.click('#ghNow')
        self.wait_synced()

    def close(self):
        self.ctx.close()


@pytest.fixture
def app(browser):
    a = App(browser)
    yield a
    assert a.errors == [], a.errors
    a.close()


@pytest.fixture
def make_app(browser):
    made = []

    def make(**kw):
        a = App(browser, **kw)
        made.append(a)
        return a
    yield make
    for a in made:
        assert a.errors == [], a.errors
        a.close()


@pytest.fixture
def github():
    return FakeGitHub()
