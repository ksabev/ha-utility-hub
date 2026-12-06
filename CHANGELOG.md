# Changelog

## 0.3.0 (2026-12-06)
- Discovered automatically when Utility Hub runs as a Home Assistant app (Supervisor discovery): confirm
  and the address and API token are filled in; a restarted app with a new token updates the entry

## 0.2.2 (2026-12-06)
- GitHub Releases are created automatically from tags (notes from this file)

## 0.2.1 (2026-12-06)
- hassfest: integration category (`energy.energy_prices`), no URLs in translation strings
- CI: hassfest, HACS validation and tests on every push

## 0.2.0 (2026-12-06)
- EUR/kWh twins (`*_kwh`) of every EUR/MWh price: electricity day/night/average/current, gas
- Brand icon, shipped in the integration (`brand/`)
- Reconfigure step: change the URL or token without losing entities
- Example package: per-session EV charging cost that follows the tariff

## 0.1.0 (2026-12-05)
- First version: config flow with reauth, night tariff hours option, price sensors for electricity
  (day/night/average/current by tariff zone), gas and water, per-meter bill and consumption sensors,
  self-reading window binary sensor, diagnostics
