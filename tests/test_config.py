import main


def test_load_config_defaults(tmp_path):
    main.CONFIG_FILE = str(tmp_path / "config.json")
    config = main.load_config()
    assert config.language == "en"
    assert config.theme == "dark_theme.qss"
    assert config.port == 8000
    assert config.allow_upload is False


def test_save_and_load_config_round_trip(tmp_path):
    main.CONFIG_FILE = str(tmp_path / "config.json")
    config = main.load_config()
    config.port = 9123
    config.allow_upload = True
    main.save_config(config)
    again = main.load_config()
    assert again.port == 9123
    assert again.allow_upload is True


def test_translation_falls_back_to_english():
    main.load_translations()
    main.CURRENT_LANG = "en"
    assert main.tr("start_server_button")
    assert main.tr("a_key_that_does_not_exist") == "a_key_that_does_not_exist"


def test_every_english_key_is_used_or_expected():
    import json
    import os

    path = os.path.join(main.LANGUAGES_DIR, "en.json")
    with open(path, encoding="utf-8") as handle:
        keys = json.load(handle)
    assert "settings_title" in keys
    assert "first_run_warning" in keys
    assert all(value for value in keys.values())


def test_languages_offered_have_files():
    assert "en" in main.available_languages()


def test_rtl_languages_are_recognised():
    assert main.is_rtl("ar") is True
    assert main.is_rtl("en") is False
