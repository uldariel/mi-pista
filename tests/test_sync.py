"""Syncing videos and clips with a private GitHub repository (simulated)."""
from fakegithub import FakeGitHub


def test_refuses_a_public_repository(make_app):
    a = make_app(github=FakeGitHub(private=False))
    a.connect_github()
    a.page.wait_for_function("document.querySelector('#syncMsg').textContent.includes('público')")
    assert a.page.is_hidden('#ghOff')


def test_rejects_a_wrong_token(make_app, github):
    a = make_app(github=github)
    a.connect_github(token='otra-clave')
    a.page.wait_for_function("document.querySelector('#syncMsg').textContent.includes('no es válida')")
    assert a.page.is_hidden('#ghOff')


def test_videos_and_clips_go_up_and_another_device_gets_them(make_app, github):
    a = make_app(github=github)
    a.add_video()
    a.mark(1, 3, 'Sombrero')
    a.connect_github()
    a.wait_synced()
    data = github.data()
    assert [s['name'] for s in data['segs'].values()] == ['Sombrero']
    (video,) = data['videos'].values()
    assert video['file'] in github.files()
    assert 'asset' not in video  # device-only field stays on the device

    b = make_app(github=github)
    b.connect_github()
    b.wait_synced()
    b.back_to_steps()
    assert b.steps() == ['Sombrero']
    b.page.click('#steps .go')
    b.page.wait_for_function("document.querySelector('#vid').readyState>=2")


def test_changes_made_while_connected_upload_by_themselves(make_app, github):
    a = make_app(github=github)
    a.connect_github()
    a.wait_synced()
    a.page.evaluate("document.querySelector('#syncMsg').textContent=''")
    a.add_video()
    a.mark(0, 2, 'Pluma')
    a.wait_synced()
    assert [s['name'] for s in github.data()['segs'].values()] == ['Pluma']


def test_deletes_and_renames_reach_the_other_device(make_app, github):
    a = make_app(github=github)
    a.add_video()
    a.mark(0, 2, 'Sombrero')
    a.mark(3, 5, 'Picadas')
    a.connect_github()
    a.wait_synced()

    b = make_app(github=github)
    b.connect_github()
    b.wait_synced()
    b.back_to_steps()
    b.page.click('[data-pen="picadas"]')
    b.page.fill('#steps form input', 'Picados')
    b.page.press('#steps form input', 'Enter')
    b.toggle_edit()
    b.page.click('#vlist [data-act=mark]')
    b.page.click('#mkList .card:has-text("Sombrero") [data-act=del]')
    b.page.click('#mkList .card:has-text("Sombrero") [data-act=del]')
    b.page.click('#mkDone')
    b.page.evaluate("document.querySelector('#syncMsg').textContent=''")
    b.wait_synced()

    a.sync_now()
    a.back_to_steps()
    assert a.steps() == ['Picados']


def test_deleting_a_video_removes_its_file_from_the_repository(make_app, github):
    a = make_app(github=github)
    a.add_video()
    a.mark(0, 2, 'Sombrero')
    a.connect_github()
    a.wait_synced()
    (path,) = [f for f in github.files() if f.startswith('videos/')]
    a.page.click('#vlist [data-act=del]')
    a.page.wait_for_selector('#vlist [data-act=del]:has-text("¿Borrar")')
    a.page.evaluate("document.querySelector('#syncMsg').textContent=''")
    a.page.click('#vlist [data-act=del]')
    a.page.wait_for_function("document.querySelector('#vstat').textContent==='Vídeo borrado.'")
    a.wait_synced()
    assert path not in github.files()
    assert github.data()['videos'] == {}
    assert github.data()['segs'] == {}


def test_disconnecting_forgets_the_token(make_app, github):
    a = make_app(github=github)
    a.connect_github()
    a.wait_synced()
    a.page.click('#ghOff')
    assert 'No conectado' in a.page.inner_text('#syncMsg')
    assert a.page.evaluate("localStorage.getItem('pista-gh')") is None
