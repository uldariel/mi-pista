"""The main screen: tabs, search, renaming steps and playing sequences."""


def make_steps(app, names, style='bachata'):
    app.tab(style)
    app.add_video()
    for i, name in enumerate(names):
        app.mark(i, i + 1, name)
    app.back_to_steps()


def test_each_tab_shows_only_its_own_steps(app):
    make_steps(app, ['Cross'], style='salsa')
    assert app.steps() == ['Cross']
    app.tab('bachata')
    assert app.steps() == []


def test_search_filters_steps_ignoring_accents(app):
    make_steps(app, ['Básicos laterales', 'Giro 180', 'Pluma'])
    app.page.fill('#q', 'basico')
    assert app.steps() == ['Básicos laterales']
    app.page.fill('#q', 'GIRO')
    assert app.steps() == ['Giro 180']
    app.page.fill('#q', 'zzz')
    assert 'Ningún paso' in app.page.inner_text('#steps')
    app.page.fill('#q', '')
    assert len(app.steps()) == 3


def test_renaming_a_step_with_the_pencil_is_kept(app):
    make_steps(app, ['Picadas'])
    app.page.click('[data-pen="picadas"]')
    app.page.fill('#steps form input', 'Picados')
    app.page.press('#steps form input', 'Enter')
    assert app.steps() == ['Picados']
    app.page.reload()
    app.page.wait_for_selector('#steps .go')
    assert app.steps() == ['Picados']


def test_clips_added_later_with_the_new_name_join_the_renamed_step(app):
    make_steps(app, ['Picadas'])
    app.page.click('[data-pen="picadas"]')
    app.page.fill('#steps form input', 'Picados')
    app.page.press('#steps form input', 'Enter')
    make_steps(app, ['Picados'])
    assert app.clip_counts() == {'Picados': 2}


def test_clip_buttons_switch_between_clips_of_a_step(app):
    make_steps(app, ['Pluma', 'Pluma'])
    app.page.click('#steps .go')
    app.page.click('#clips button >> nth=1')
    app.page.wait_for_function("document.querySelector('#info').textContent.startsWith('Clip 2 de 2')")
    app.page.wait_for_function("document.querySelector('#vid').currentTime>=0.95")


def test_seek_bar_moves_within_the_clip(app):
    make_steps(app, ['Pluma'])
    app.page.click('#steps .go')
    app.page.click('#play')  # pause
    app.page.wait_for_function("document.querySelector('#vid').paused")
    app.page.eval_on_selector('#seek', "e=>{e.value=500;e.dispatchEvent(new Event('input'))}")
    assert abs(app.video('currentTime') - 0.5) < 0.05
    assert app.page.inner_text('#time') == '0:00.5 / 0:01.0'


def test_sequence_plays_steps_one_after_another_muted_and_loops(app):
    make_steps(app, ['Pluma', 'Abrigo'])
    app.page.click('[data-add="pluma"]')
    app.page.click('[data-add="abrigo"]')
    assert app.page.locator('#seqBox li').count() == 2
    app.page.click('#seqBox [data-q=play]')
    app.page.wait_for_function("document.querySelector('#info').textContent==='Secuencia · paso 1 de 2'")
    assert app.video('muted') is True
    assert app.page.inner_text('#name') == 'Pluma'
    app.page.wait_for_function("document.querySelector('#info').textContent==='Secuencia · paso 2 de 2'", timeout=5000)
    assert app.page.inner_text('#name') == 'Abrigo'
    app.page.wait_for_function("document.querySelector('#info').textContent==='Secuencia · paso 1 de 2'", timeout=5000)
    app.page.click('#seqBox [data-q=play]')  # stop
    assert app.video('muted') is False


def test_sequence_can_be_reordered_and_emptied(app):
    make_steps(app, ['Pluma', 'Abrigo'])
    app.page.click('[data-add="pluma"]')
    app.page.click('[data-add="abrigo"]')
    app.page.click('#seqBox [data-up="1"]')
    assert app.page.locator('#seqBox li span').all_inner_texts() == ['Abrigo', 'Pluma']
    app.page.click('#seqBox [data-rm="0"]')
    assert app.page.locator('#seqBox li span').all_inner_texts() == ['Pluma']
    app.page.click('#seqBox [data-q=clear]')
    assert app.page.locator('#seqBox li').count() == 0
