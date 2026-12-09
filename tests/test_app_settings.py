import json

from app_settings import MAX_UPLOAD_MB, AppConfig


def test_defaults_are_sane():
    config = AppConfig()
    assert config.port == 8000
    assert config.use_mdns is True
    assert config.idle_timeout_minutes == 30
    assert config.close_to_tray is True


def test_round_trip(tmp_path):
    path = tmp_path / "config.json"
    config = AppConfig(
        port=9000, share_folder="/tmp/share", allow_upload=True, language="ar"
    )
    config.save(path)
    loaded = AppConfig.load(path)
    assert loaded.port == 9000
    assert loaded.share_folder == "/tmp/share"
    assert loaded.allow_upload is True
    assert loaded.language == "ar"


def test_bad_values_fall_back_instead_of_crashing(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "port": "not a port",
                "language": "klingon",
                "theme": "purple.qss",
                "max_upload_size_mb": -5,
                "idle_timeout_minutes": 999999,
                "allow_upload": "yes",
                "bind_address": "",
            }
        ),
        encoding="utf-8",
    )
    config = AppConfig.load(path)
    assert config.port == 8000
    assert config.language == "en"
    assert config.theme == "dark_theme.qss"
    assert config.max_upload_size_mb == 1
    assert config.idle_timeout_minutes == 24 * 60
    assert config.allow_upload is True
    assert config.bind_address == "0.0.0.0"


def test_missing_file_gives_defaults(tmp_path):
    assert AppConfig.load(tmp_path / "nope.json") == AppConfig()


def test_corrupt_file_gives_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("{not json", encoding="utf-8")
    assert AppConfig.load(path) == AppConfig()


def test_unknown_keys_are_kept(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"port": 8000, "future_setting": 42}), encoding="utf-8")
    config = AppConfig.load(path)
    assert config.extras == {"future_setting": 42}
    config.save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["future_setting"] == 42


def test_password_is_stored_only_as_a_hash(tmp_path):
    path = tmp_path / "config.json"
    config = AppConfig()
    config.set_password("correct horse")
    config.save(path)
    written = path.read_text(encoding="utf-8")
    assert "correct horse" not in written
    assert config.check_password("correct horse") is True
    assert config.check_password("wrong") is False
    assert AppConfig.load(path).check_password("correct horse") is True


def test_clearing_the_password_clears_the_hash():
    config = AppConfig()
    config.set_password("secret")
    config.set_password(None)
    assert config.password_required is False
    assert config.password_hash == ""
    assert config.check_password("secret") is False


def test_a_stray_password_key_does_not_enable_the_lock(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"use_password": True}), encoding="utf-8")
    assert AppConfig.load(path).password_required is False


def test_upload_cap_and_idle_time_reach_the_server():
    config = AppConfig(
        max_upload_size_mb=64, limit_upload_size=True, idle_timeout_minutes=5
    )
    settings = config.to_server_settings()
    assert settings.max_upload_size_mb == 64
    assert settings.idle_timeout_minutes == 5.0
    config.limit_upload_size = False
    assert config.to_server_settings().max_upload_size_mb == 0


def test_server_settings_carry_the_hash_not_the_plain_text():
    config = AppConfig()
    config.set_password("hunter2")
    settings = config.to_server_settings()
    assert settings.password is None
    assert settings.password_hash == config.password_hash


def test_typed_password_wins_over_the_stored_hash():
    config = AppConfig()
    config.set_password("old")
    settings = config.to_server_settings(password="new")
    assert settings.password == "new"
    assert settings.password_hash != config.password_hash


def test_upload_cap_upper_bound_is_accepted():
    assert (
        AppConfig.from_mapping({"max_upload_size_mb": MAX_UPLOAD_MB}).max_upload_size_mb
        == MAX_UPLOAD_MB
    )
