from magnet_evals.engines import ENGINE_SPECS


def test_engine_names():
    assert set(ENGINE_SPECS) == {'harbor', 'helm', 'olmo_eval', 'inspect_ai'}
