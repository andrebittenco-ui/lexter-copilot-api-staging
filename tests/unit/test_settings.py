from lexter_copilot.core import settings


def test_settings_paths():
    assert settings.PROJ_DIR.exists()
    assert settings.FRONT_DIR.exists()
