"""FastAPI dependency wiring. Kept thin -- most services read settings via
`get_settings()` directly (it's an `lru_cache`d singleton already), so this
mainly exists as the one place a route would override a dependency in tests."""
from app.core.config import Settings, get_settings


def settings_dependency() -> Settings:
    return get_settings()
