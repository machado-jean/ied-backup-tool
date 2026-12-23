from dataclasses import replace
from pathlib import Path

import pytest

from src.config.config_manager import AppConfig, ConfigError, load_config, parse_config, save_config

BASE_CONFIG = {
    "colaborador": "Colaborador Exemplo",
    "atu_path": "C:/BKP/ATU",
    "his_path": "C:/BKP/HIS",
}


def test_onedrive_sync_verification_is_enabled_by_default() -> None:
    assert parse_config(BASE_CONFIG).verify_onedrive_sync is True


@pytest.mark.parametrize("raw_value", ["false", 0, None, []])
def test_invalid_onedrive_sync_value_falls_back_to_enabled(raw_value) -> None:
    config = parse_config({**BASE_CONFIG, "verify_onedrive_sync": raw_value})

    assert config.verify_onedrive_sync is True


def test_disabled_onedrive_sync_verification_is_saved_and_loaded(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    save_config(path, parse_config({**BASE_CONFIG, "verify_onedrive_sync": False}))

    assert '"verify_onedrive_sync": false' in path.read_text(encoding="utf-8")
    assert load_config(path).verify_onedrive_sync is False


def test_parse_config_normalizes_collaborator() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
        }
    )

    assert config.collaborator == "COLABORADOR EXEMPLO"
    assert config.collaborator_first_name == "COLABORADOR"
    assert config.collaborator_last_name == "EXEMPLO"
    assert config.atu_path == Path("C:/BKP/ATU")
    assert config.his_path == Path("C:/BKP/HIS")
    assert config.language == "pt_BR"


def test_parse_config_prefers_first_and_last_name_fields() -> None:
    config = parse_config(
        {
            "nome": "Colaborador",
            "sobrenome": "Exemplo",
            "colaborador": "LEGADO",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
        }
    )

    assert config.collaborator == "COLABORADOR EXEMPLO"
    assert config.collaborator_first_name == "COLABORADOR"
    assert config.collaborator_last_name == "EXEMPLO"


def test_parse_config_compacts_legacy_collaborator_to_first_and_last_name() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Nome Sobrenome",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
        }
    )

    assert config.collaborator == "COLABORADOR SOBRENOME"
    assert config.collaborator_first_name == "COLABORADOR"
    assert config.collaborator_last_name == "SOBRENOME"


def test_parse_config_keeps_single_legacy_collaborator_name() -> None:
    config = parse_config(
        {
            "colaborador": "Jean",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
        }
    )

    assert config.collaborator == "JEAN"
    assert config.collaborator_first_name == "JEAN"
    assert config.collaborator_last_name == ""


def test_parse_config_accepts_language() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "language": "en_US",
        }
    )

    assert config.language == "en_US"


def test_load_config_accepts_utf8_bom_from_windows_powershell(tmp_path: Path) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_bytes(
        b'\xef\xbb\xbf{"colaborador":"SUPORTE TESTE","atu_path":"ATU","his_path":"HIS"}'
    )

    config = load_config(config_path)

    assert config.collaborator == "SUPORTE TESTE"


def test_parse_config_accepts_explicit_theme() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "theme": "dark",
        }
    )

    assert config.theme == "dark"


def test_parse_config_uses_system_theme_when_preference_is_missing_or_invalid() -> None:
    base = {
        "colaborador": "Colaborador Exemplo",
        "atu_path": "C:/BKP/ATU",
        "his_path": "C:/BKP/HIS",
    }

    assert parse_config(base).theme is None
    assert parse_config({**base, "theme": "automatic"}).theme is None


def test_parse_config_accepts_project_types() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "project_types": ["digsi5", "sel"],
        }
    )

    assert config.project_types == ("digsi5", "sel")


def test_parse_config_accepts_software_versions() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "software_versions": {"ingeteam": "5.5.4", "empty": " "},
        }
    )

    assert config.software_versions == {"ingeteam": "5.5.4"}


def test_parse_config_accepts_startup_instruction_preference() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "show_startup_instructions": False,
        }
    )

    assert config.show_startup_instructions is False


def test_parse_config_accepts_history_cleanup_preferences() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "history_cleanup": {
                "retention_days": 45,
            },
        }
    )

    assert config.history_cleanup.retention_days == 45


def test_parse_config_defaults_invalid_history_cleanup_preferences() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "history_cleanup": {
                "retention_days": "30",
            },
        }
    )

    assert config.history_cleanup.retention_days == 30


def test_parse_config_accepts_zero_retention_to_disable_cleanup() -> None:
    config = parse_config(
        {
            "colaborador": "Colaborador Exemplo",
            "atu_path": "C:/BKP/ATU",
            "his_path": "C:/BKP/HIS",
            "history_cleanup": {
                "retention_days": 0,
            },
        }
    )

    assert config.history_cleanup.retention_days == 0


def test_save_config_writes_history_cleanup_retention_only(tmp_path: Path) -> None:
    path = tmp_path / "config.json"

    save_config(
        path,
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
        ),
    )

    text = path.read_text(encoding="utf-8")

    assert '"history_cleanup"' in text
    assert '"retention_days": 30' in text
    assert '"nome": "COLABORADOR"' in text
    assert '"theme"' not in text


def test_save_config_writes_theme_only_after_explicit_selection(tmp_path: Path) -> None:
    path = tmp_path / "config.json"
    save_config(
        path,
        AppConfig(
            collaborator="COLABORADOR",
            atu_path=tmp_path / "ATU",
            his_path=tmp_path / "HIS",
            theme="dark",
        ),
    )

    assert '"theme": "dark"' in path.read_text(encoding="utf-8")


def test_parse_config_requires_paths() -> None:
    with pytest.raises(ConfigError, match="his_path"):
        parse_config({"colaborador": "Colaborador Exemplo", "atu_path": "C:/BKP/ATU"})


def test_interrupted_save_keeps_previous_config(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "config.json"
    config = parse_config({"colaborador": "NOME SOBRENOME", "atu_path": "A", "his_path": "H"})
    save_config(path, config)

    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", fail)
    with pytest.raises(OSError, match="disk full"):
        save_config(path, replace(config, theme="dark"))

    assert load_config(path) == config
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize("content", [b"\x00\x00", b"\xff\xfe\xfa", b"[]", b"{"])
def test_damaged_config_has_a_clear_error(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(content)

    with pytest.raises(ConfigError):
        load_config(path)
