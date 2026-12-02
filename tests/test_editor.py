"""Adding class videos, marking clips and managing them in the editor."""


def test_new_app_is_empty_with_a_hint(app):
    assert app.steps() == []
    assert 'Aún no hay pasos' in app.page.inner_text('#steps')


def test_marked_clip_appears_as_a_step_and_loops_inside_its_marks(app):
    app.add_video()
    app.mark(1, 3, 'Sombrero')
    app.back_to_steps()
    assert app.steps() == ['Sombrero']
    app.page.click('#steps .go:has-text("Sombrero")')
    app.page.wait_for_function("!document.querySelector('#vid').paused")
    app.page.wait_for_timeout(2600)  # longer than the clip: it must have looped
    assert 1 - 0.1 <= app.video('currentTime') <= 3 + 0.2
    assert 'Clip 1 de 1' in app.page.inner_text('#info')


def test_clips_with_the_same_name_group_together_ignoring_accents_and_case(app):
    app.add_video()
    app.mark(0, 2, 'Básicos laterales')
    app.page.click('#mkDone')
    app.add_video()
    app.mark(4, 6, 'basicos LATERALES')
    app.back_to_steps()
    assert app.clip_counts() == {'Básicos laterales': 2}
    app.page.click('#steps .go')
    assert app.page.locator('#clips button').count() == 2


def test_minus_plus_mark_the_current_moment_when_unset_and_pause(app):
    app.add_video()
    app.page.click('#play')
    app.page.wait_for_function("!document.querySelector('#vid').paused")
    app.seek_video(2)
    app.page.click('[data-adj="a,0.1"]')
    assert app.page.inner_text('#aT') == '0:02.0'
    assert app.video('paused') is True
    app.page.click('[data-adj="a,0.1"]')
    assert app.page.inner_text('#aT') == '0:02.1'
    app.seek_video(5)
    app.page.click('[data-adj="b,-0.1"]')
    assert app.page.inner_text('#bT') == '0:05.0'


def test_end_mark_cannot_be_before_start(app):
    app.add_video()
    app.seek_video(4)
    app.page.click('#setA')
    app.seek_video(2)
    app.page.click('#setB')
    assert 'después del inicio' in app.page.inner_text('#mkMsg')
    assert app.page.inner_text('#bT') == '—'


def test_saving_needs_marks_and_a_name(app):
    app.add_video()
    app.page.click('#mkSave')
    assert 'Marca el inicio y el fin' in app.page.inner_text('#mkMsg')
    app.seek_video(1)
    app.page.click('#setA')
    app.seek_video(2)
    app.page.click('#setB')
    app.page.click('#mkSave')
    assert 'nombre' in app.page.inner_text('#mkMsg')


def test_renaming_a_clip_with_the_pencil_moves_it_to_that_step(app):
    app.add_video()
    app.mark(0, 2, 'Sombrero')
    app.mark(3, 5, 'Pluma')
    app.page.click('#mkList .card:has-text("Pluma") .nm')
    app.page.fill('#mkList form input', 'sombrero')
    app.page.press('#mkList form input', 'Enter')
    app.page.wait_for_function("document.querySelector('#mkMsg').textContent.includes('renombrado')")
    app.back_to_steps()
    assert app.clip_counts() == {'Sombrero': 2}


def test_escape_cancels_a_clip_rename(app):
    app.add_video()
    app.mark(0, 2, 'Sombrero')
    app.page.click('#mkList .nm')
    app.page.fill('#mkList form input', 'Otro nombre')
    app.page.press('#mkList form input', 'Escape')
    app.back_to_steps()
    assert app.steps() == ['Sombrero']


def test_deleting_a_clip_asks_twice(app):
    app.add_video()
    app.mark(0, 2, 'Sombrero')
    app.page.click('#mkList [data-act=del]')
    assert app.page.locator('#mkList .card').count() == 1
    app.page.click('#mkList [data-act=del]')
    app.page.wait_for_function("document.querySelectorAll('#mkList .card').length===0")
    app.back_to_steps()
    assert app.steps() == []


def test_deleting_a_video_removes_its_clips(app):
    app.add_video()
    app.mark(0, 2, 'Sombrero')
    app.page.click('#mkDone')
    app.page.click('#vlist [data-act=del]')
    app.page.wait_for_selector('#vlist [data-act=del]:has-text("¿Borrar")')
    app.page.click('#vlist [data-act=del]')
    app.page.wait_for_function("document.querySelector('#vstat').textContent==='Vídeo borrado.'")
    assert app.page.locator('#vlist .card').count() == 0
    app.back_to_steps()
    assert app.steps() == []


def test_everything_is_kept_after_reloading(app):
    app.add_video()
    app.mark(0, 2, 'Sombrero')
    app.page.reload()
    app.page.wait_for_selector('#steps .go')
    assert app.steps() == ['Sombrero']
    app.page.click('#steps .go')
    app.page.wait_for_function("document.querySelector('#vid').readyState>=2")
