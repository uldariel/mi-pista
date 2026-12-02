"""Backup files and videos shared from other apps."""
from conftest import VIDEO


def test_backup_exported_on_one_device_restores_on_another(make_app, tmp_path):
    a = make_app()
    a.add_video()
    a.mark(0, 2, 'Sombrero')
    a.page.click('#mkDone')
    with a.page.expect_download() as dl:
        a.page.click('#expBtn')
    path = tmp_path / 'copia.pista'
    dl.value.save_as(path)
    assert dl.value.suggested_filename.endswith('.pista')

    b = make_app()
    b.toggle_edit()
    b.page.set_input_files('#impFile', str(path))
    b.page.wait_for_function("document.querySelector('#bkMsg').textContent.startsWith('Copia importada')")
    assert '1 vídeos y 1 trozos' in b.page.inner_text('#bkMsg')
    b.back_to_steps()
    assert b.steps() == ['Sombrero']
    b.page.click('#steps .go')
    b.page.wait_for_function("document.querySelector('#vid').readyState>=2")


def test_importing_a_file_that_is_not_a_backup_fails_cleanly(app, tmp_path):
    bad = tmp_path / 'otra.pista'
    bad.write_text('hola')
    app.toggle_edit()
    app.page.set_input_files('#impFile', str(bad))
    app.page.wait_for_function("document.querySelector('#bkMsg').textContent.includes('no es una copia')")


def put_shared_video(app):
    """Store a video the way the service worker does when Android shares one."""
    with open(VIDEO, 'rb') as f:
        data = list(f.read())
    app.page.evaluate("""async bytes => {
        const c = await caches.open('mi-pista-inbox');
        await c.put(new Request('inbox/1'), new Response(new Uint8Array(bytes),
          {headers: {'Content-Type': 'video/mp4', 'X-Name': encodeURIComponent('Clase martes.mp4')}}));
    }""", data)
    app.page.goto('https://mipista.test/?compartido=1')
    app.page.wait_for_selector('#inbox:not([hidden])')


def test_shared_video_asks_the_style_and_opens_the_marking_panel(app):
    put_shared_video(app)
    assert 'Has compartido un vídeo' in app.page.inner_text('#inbox')
    assert '?' not in app.page.url  # the share marker is removed from the address
    app.page.click('#inbox [data-in=salsa]')
    app.page.wait_for_selector('#markp:not([hidden])')
    assert app.page.evaluate('document.body.dataset.style') == 'salsa'
    assert app.page.inner_text('#mkTitle') == 'Marcar trozos: Clase martes'
    assert app.page.evaluate("document.querySelector('#inbox').hidden")


def test_shared_video_can_be_discarded(app):
    put_shared_video(app)
    app.page.click('#inbox [data-in=no]')
    app.page.wait_for_selector('#inbox', state='hidden')
    assert app.page.locator('#vlist .card').count() == 0
