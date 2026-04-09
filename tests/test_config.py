"""Tests for configuration module."""
import os
import pytest

from src.config import load_config, Config, ConfigValidationError, validate_environment


def test_load_config_minimal(tmp_path):
    """Minimal config should use defaults."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("game:\n  topic: Test Topic\nai:\n  provider: vertexai\n")

    config = load_config(str(config_file))
    assert config.game.topic == "Test Topic"
    assert config.game.players_count == 8
    assert config.ai.model == "gemini-3.0-flash"
    assert config.ai.location == "global"


def test_load_config_missing_file():
    """Missing config file should raise error."""
    with pytest.raises(ConfigValidationError):
        load_config("/nonexistent/config.yaml")


def test_load_config_empty_file(tmp_path):
    """Empty config file should raise error."""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("")

    with pytest.raises(ConfigValidationError):
        load_config(str(config_file))


def test_validate_environment_missing_project_id():
    """Should report missing GCP_PROJECT_ID."""
    # Temporarily clear env var
    old_val = os.environ.get("GCP_PROJECT_ID")
    os.environ.pop("GCP_PROJECT_ID", None)

    try:
        config = Config(
            game={"topic": "Test"},
            cards={"database": "/dev/null"},
            personas={"database": "/dev/null"},
            ai={"provider": "vertexai"},
        )
        errors = validate_environment(config)
        assert any("GCP_PROJECT_ID" in e for e in errors)
    finally:
        if old_val:
            os.environ["GCP_PROJECT_ID"] = old_val


def test_validate_environment_provider_override_skips_vertex_checks():
    config = Config(
        game={"topic": "Test"},
        cards={"database": "/dev/null"},
        personas={"database": "/dev/null"},
        ai={"provider": "vertexai"},
    )
    errors = validate_environment(config, provider_override="mock")
    assert not any("GCP_PROJECT_ID" in e for e in errors)


def test_validate_environment_openrouter_missing_key():
    old_val = os.environ.get("OPENROUTER_API_KEY")
    os.environ.pop("OPENROUTER_API_KEY", None)
    try:
        config = Config(
            game={"topic": "Test"},
            cards={"database": "/dev/null"},
            personas={"database": "/dev/null"},
            ai={"provider": "openrouter"},
        )
        errors = validate_environment(config)
        assert any("OPENROUTER_API_KEY" in e for e in errors)
    finally:
        if old_val is not None:
            os.environ["OPENROUTER_API_KEY"] = old_val


def test_validate_environment_zhipu_missing_key():
    old_val = os.environ.get("ZHIPU_API_KEY")
    os.environ.pop("ZHIPU_API_KEY", None)
    try:
        config = Config(
            game={"topic": "Test"},
            cards={"database": "/dev/null"},
            personas={"database": "/dev/null"},
            ai={"provider": "zhipu"},
        )
        errors = validate_environment(config)
        assert any("ZHIPU_API_KEY" in e for e in errors)
    finally:
        if old_val is not None:
            os.environ["ZHIPU_API_KEY"] = old_val
