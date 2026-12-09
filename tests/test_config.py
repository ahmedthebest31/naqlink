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


def test_every_language_has_the_same_keys_as_english():
    import json
    import os

    folder = main.LANGUAGES_DIR
    with open(os.path.join(folder, "en.json"), encoding="utf-8") as handle:
        english = json.load(handle)
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json") or name == "en.json":
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            other = json.load(handle)
        missing = sorted(set(english) - set(other))
        assert not missing, f"{name} is missing {missing}"
        assert all(other[key] for key in other)


def test_arabic_is_offered_and_switches_direction(qapp):
    main.load_translations()
    assert "ar" in main.available_languages()
    assert main.is_rtl("ar")
    from PySide6.QtCore import Qt

    main.apply_layout_direction(qapp, "ar")
    assert qapp.layoutDirection() == Qt.LayoutDirection.RightToLeft
    main.apply_layout_direction(qapp, "en")
    assert qapp.layoutDirection() == Qt.LayoutDirection.LeftToRight
