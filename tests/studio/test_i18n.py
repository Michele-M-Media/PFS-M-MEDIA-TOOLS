import json
from pathlib import Path

from mkpfs_studio.i18n import (
    DEFAULT_LANGUAGE,
    LANGUAGE_NAMES,
    TRANSLATIONS,
    available_languages,
    bundled_locale_dir,
    catalogue_coverage,
    format_fields,
    language_code_from_name,
    load_catalogues,
    normalize_language,
    translate,
)


def test_english_is_canonical_default() -> None:
    assert DEFAULT_LANGUAGE == "en"
    assert LANGUAGE_NAMES["en"] == "English"
    assert translate("tab.create") == "Create"


def test_representative_translations() -> None:
    assert translate("tab.create", "it") == "Crea"
    assert translate("tab.create", "es-MX") == "Crear"
    assert translate("tab.create", "fr-FR") == "Créer"
    assert translate("tab.create", "de-DE") == "Erstellen"
    assert translate("tab.create", "zh-CN") == "创建"
    assert translate("tab.create", "ja-JP") == "作成"
    assert translate("tab.create", "ar-SA") == "إنشاء"


def test_all_bundled_catalogues_are_complete_and_format_compatible() -> None:
    english = TRANSLATIONS[DEFAULT_LANGUAGE]
    english_keys = set(english)
    for path in bundled_locale_dir().glob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        code = payload["meta"]["code"]
        strings = payload["strings"]
        assert set(strings) == english_keys, code
        for key, value in strings.items():
            assert format_fields(value) == format_fields(english[key]), (code, key)
        assert catalogue_coverage(code) == 1.0


def test_unknown_language_falls_back_to_english() -> None:
    assert normalize_language("xx-Unknown") == "en"
    assert translate("status.ready", "xx-Unknown") == "Ready"


def test_language_display_names_round_trip() -> None:
    choices = available_languages()
    assert len(choices) >= 18
    for code, display_name in choices:
        assert language_code_from_name(display_name) == code


def test_locale_directory_is_inside_package() -> None:
    directory = bundled_locale_dir()
    assert directory.name == "locales"
    assert (directory / "en.json").is_file()


def test_partial_custom_catalogue_can_be_loaded(tmp_path) -> None:
    pack = {
        "meta": {"code": "eo", "name": "Esperanto", "native_name": "Esperanto"},
        "strings": {"tab.create": "Krei"},
    }
    (tmp_path / "eo.json").write_text(json.dumps(pack, ensure_ascii=False), encoding="utf-8")
    translations, metadata = load_catalogues([tmp_path])
    assert translations["eo"]["tab.create"] == "Krei"
    assert metadata["eo"]["native_name"] == "Esperanto"
    assert "status.ready" not in translations["eo"]
