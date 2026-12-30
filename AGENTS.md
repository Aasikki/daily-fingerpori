# Repository Agent Guide

## Integration
- Domain: `daily_fingerpori`; display name: `Daily Fingerpori`; version: `v1.1.6`.
- Manifest: `iot_class: cloud_polling`; no dependencies or Python requirements.
- Architecture: Home Assistant `ConfigEntry`, user/options flows, and `DataUpdateCoordinator`.
- Default refresh interval is 3 hours (configurable in entry options); the `button` platform can request an immediate refresh.
- Platforms: `image` entity and `button` entity; no sensor platform.
- Fetch: poll RSS feed `https://darkball.net/fingerpori/?feed=rss`; prefer the first item's `enclosure.url`, else parse an image URL from item XML.
- Cache: download the latest GIF to `<config>/www/fingerpori_latest.gif` via an executor write; keep the existing file unchanged on feed/image failure.
- Image entities read cached bytes and rotate access tokens on coordinator updates; publication date is exposed as the entity state.

## CI & Releases
- Workflows: `validate.yaml`, `hassfest.yaml`, `release.yml`.
- `hacs.json`: package name `Daily Fingerpori`, Finland locale; root content disabled, README rendered, and `daily-fingerpori.zip` released from ZIP releases.
- No `tests/` directory or `pyproject.toml` exists; do not invent pytest, Ruff, or mypy commands.

## Responsibility Map
- `custom_components/daily_fingerpori/__init__.py`: ConfigEntry setup, RSS/image coordinator, cache path, platform forwarding.
- `custom_components/daily_fingerpori/const.py`: Domain, display name, cached filename, feed URL, and refresh option key.
- `custom_components/daily_fingerpori/config_flow.py`: Initial entry and options flows for the refresh interval.
- `custom_components/daily_fingerpori/image_entity.py`: Coordinator-backed image entity, stable IDs, cached image reads, timestamps, and device metadata.
- `custom_components/daily_fingerpori/button.py`: Manual coordinator refresh button entity and device metadata.
- `custom_components/daily_fingerpori/image.py`: Legacy platform setup plus ConfigEntry image setup and image fetching fallback.
- `custom_components/daily_fingerpori/translations/en.json`: English translation resource filename only.
- `custom_components/daily_fingerpori/translations/fi.json`: Finnish translation resource filename only.
- `hacs.json`: HACS package and ZIP release metadata.
- `.github/workflows/validate.yaml`: Validation workflow.
- `.github/workflows/hassfest.yaml`: Hassfest workflow.
- `.github/workflows/release.yml`: Release workflow.

## Strict Rules
- Never search or read `.git/`, `__pycache__/`, `.venv/`, `venv/`, `.pytest_cache/`, `.ruff_cache/`, `node_modules/`, or `brand/`.
- Skip `translations/` and `.github/` unless the task changes UI text or CI/release behavior.
- Keep this file accurate and strictly under 45 lines whenever Python modules or platforms are added, renamed, or removed.
