"""Phone layout: header and video stay put, nothing spills sideways."""
import json

from conftest import DESKTOP, ROOT

NAMES = ['Sombrero', 'Pluma', 'Abrigo', 'Cuadrado', 'Bandeja', 'Setenta', 'Enchufla', 'Giro 180', 'Cross', 'Picadas']


def fill(app):
    app.add_video()
    for i, n in enumerate(NAMES):
        app.mark(i, i + 1, n)


def video_top(app):
    return app.page.evaluate("Math.round(document.querySelector('.screen').getBoundingClientRect().top)")


def no_sideways_overflow(app):
    return app.page.evaluate('document.documentElement.scrollWidth <= innerWidth')


def test_video_stays_fixed_while_the_step_list_scrolls(app):
    fill(app)
    app.back_to_steps()
    app.page.click('#steps .go')
    top = video_top(app)
    app.page.mouse.move(180, 700)
    app.page.mouse.wheel(0, 2000)
    app.page.wait_for_function("document.querySelector('.list').scrollTop>0")
    assert video_top(app) == top
    assert app.page.evaluate('scrollY') == 0
    assert no_sideways_overflow(app)


def test_video_stays_fixed_while_the_marking_panel_scrolls(app):
    fill(app)
    top = video_top(app)
    app.page.mouse.move(180, 700)
    app.page.mouse.wheel(0, 2000)
    app.page.wait_for_function("document.querySelector('.player').scrollTop>0")
    assert video_top(app) == top
    assert no_sideways_overflow(app)


def test_header_buttons_fit_on_a_small_phone(app):
    for editing in (False, True):
        if editing:
            app.toggle_edit()
        box = app.page.locator('#editBtn').bounding_box()
        assert box['width'] > 60 and box['x'] + box['width'] <= 360
        tabs = app.page.locator('.tabs').bounding_box()
        assert tabs['x'] + tabs['width'] <= 360
    assert app.page.inner_text('#editBtn') == '← Pasos'


def test_desktop_uses_two_columns_and_long_labels(make_app):
    a = make_app(device=DESKTOP)
    assert a.page.inner_text('#editBtn') == '✎ Editar vídeos'
    player, lst = a.page.locator('.player').bounding_box(), a.page.locator('.list').bounding_box()
    assert lst['x'] > player['x'] + player['width'] - 1


def test_manifest_and_offline_files_exist():
    m = json.loads((ROOT / 'manifest.webmanifest').read_text())
    assert m['display'] == 'standalone'
    assert m['share_target']['params']['files'][0]['name'] == 'video'
    for icon in m['icons']:
        assert (ROOT / icon['src']).is_file()
    sw = (ROOT / 'sw.js').read_text()
    core = json.loads(sw.split('const CORE=')[1].split(';')[0])
    for f in core:
        assert f == './' or (ROOT / f).is_file(), f
