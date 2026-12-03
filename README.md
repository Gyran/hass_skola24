# Skola24

Vårdnadshavare mot Skola24. Kräver Home Assistant 2026.11.1.

`custom_components/skola24/` är det Marketplace installerar. En device per barn. Meddelandet är en `text`-entitet: skriver du i den sparas det som dagens lapp i Skola24, och tomt rensar den. Sensorer: ordinarie tider, undantagstider och pågående lektion (hela dagens schema ligger i attributet `timetable`). En diagnostikknapp hämtar nytt direkt. Inget standardmeddelande i integrationen. Automationen skickar texten via `text.set_value`.

## HASS

Inloggning ligger i config entry, inte i git. Meddelandetexten bor i automationen.

<!-- ha-marketplace:exclude-start -->

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=skola24)

`server.py` är stdio-MCP för Cursor. Samma klient. Barn, schema, läs och skriv dagens ändring.

## Lokal MCP

```bash
uv sync
cp .env.example .env
```

`.env` har `USERNAME` och `PASSWORD`. Committa den inte. Cookie-jar hamnar i `data/session.json`.

```json
"skola24": {
  "command": "/Users/gyran/projects/hass_skola24/bin/mcp"
}
```

## Utveckling

```bash
scripts/setup      # .venv-ha med Home Assistant och ruff
scripts/develop    # kör HA på http://localhost:8123 med integrationen
scripts/lint       # formaterar och fixar på plats, --check för bara läsning
scripts/test       # pytest i egen venv (.venv-test)
```

`pyproject.toml` och `uv.lock` finns bara för MCP-servern. Integrationen beror inte på `mcp`.

## Release

```bash
bin/release 0.3.0          # branch release-0.3.0, bumpar version, kör test, öppnar PR
bin/release --tag 0.3.0    # efter merge: taggar main och pushar taggen
```

Versionen bumpas i `manifest.json`, `pyproject.toml` och `uv.lock`. Workflowen `Release` gör GitHub-releasen av taggen. Det är den ett manuellt tillagt repo installerar från.

<!-- ha-marketplace:exclude-end -->
