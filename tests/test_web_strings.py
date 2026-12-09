from web_strings import ARABIC, is_arabic, translate


def test_english_passes_through():
    assert translate("Shared Files", "en") == "Shared Files"
    assert translate("Shared Files", None) == "Shared Files"


def test_arabic_is_used_when_the_share_is_arabic():
    assert translate("Shared Files", "ar") == ARABIC["Shared Files"]
    assert is_arabic("ar") is True
    assert is_arabic("en") is False


def test_an_untranslated_string_falls_back_to_english():
    assert (
        translate("Something nobody translated", "ar") == "Something nobody translated"
    )


def test_every_arabic_entry_is_filled_in():
    assert all(value.strip() for value in ARABIC.values())


def test_arabic_share_page_renders_in_arabic(tmp_path):
    from server_handler import ServerSettings, create_app

    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    app = create_app(
        ServerSettings(
            share_path=str(tmp_path),
            language="ar",
            allow_upload=True,
            state_dir=str(tmp_path),
        )
    )
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    assert 'dir="rtl"' in page
    assert 'lang="ar"' in page
    assert "الملفات المشاركة" in page
    assert "رفع ملف" in page
    assert "Shared Files" not in page


def test_english_share_page_stays_english(tmp_path):
    from server_handler import ServerSettings, create_app

    app = create_app(ServerSettings(share_path=str(tmp_path), language="en"))
    page = app.test_client().get("/").get_data(as_text=True)
    assert 'dir="ltr"' in page
    assert "Shared Files" in page
