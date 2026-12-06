<p align="center"><img src="custom_components/utility_hub/brand/icon.png" width="96" alt=""></p>

# Utility Hub for Home Assistant

**[ENGLISH VERSION BELOW](#english)**

Custom integration за [Utility Hub](https://github.com/ksabev/utility-hub), self-hosted таблото за
битови сметки (ток, газ, вода). Превръща прочетеното от фактурите в entity-та в Home Assistant. Най-важното
от тях са **цените по тарифи**, които се включват директно в Energy dashboard-а.

> Стойностите идват от фактурите, затова изостават с до месец. Така таксуват доставчиците. Пак е много
> по-добре от ръчно въведена константа.

## Entity-та

На устройството **Utility Hub**:

| Entity | Единица | |
|---|---|---|
| `sensor.utility_hub_electricity_price_day` / `_night` | EUR/MWh | (енергия + мрежа) с ДДС, по тарифа |
| `sensor.utility_hub_electricity_price_average` | EUR/MWh | сума по фактури ÷ kWh за 12 месеца |
| `sensor.utility_hub_electricity_price_current` | EUR/MWh | дневната или нощната цена, според това коя важи **сега** |
| `…_kwh` към всички горни, напр. `sensor.utility_hub_electricity_price_current_kwh` | EUR/kWh | същите цени в единицата, в която се говори |
| `sensor.utility_hub_electricity_tariff` | `day` / `night` | текущата тарифа, за автоматизации |
| `sensor.utility_hub_gas_price` / `_average` (+ `_kwh`) | EUR/MWh | (газ + разпределение + снабдяване) с ДДС |
| `sensor.utility_hub_water_price` / `_average` | EUR/m³ | всички услуги с ДДС |
| `sensor.utility_hub_year_cost` | EUR | всички сметки от началото на годината |
| `sensor.utility_hub_last_update`, `binary_sensor.utility_hub_fetch_problem` | | диагностика |

За всеки измервател има отделно устройство, кръстено на името му в Utility Hub. Например за измервател
„Основен“ entity-тата са `sensor.osnoven_last_bill` и т.н. На него има:
- последна сметка;
- последна фактурирана консумация (дневни/нощни kWh като атрибути);
- разход и консумация от началото на годината.

Сметките за вода имат и `binary_sensor.<име>_self_reading`. Той е **on**, докато периодът за самоотчет е
отворен и още няма подадено показание. Атрибути: `start`, `end`, `days_left`, `url`.

### Energy dashboard

- **Ток:** *Use an entity with current price* → `sensor.utility_hub_electricity_price_current`. Всеки час
  се смята по своята тарифа. Нощното зареждане на колата излиза евтино, а случайното дневно — не.
- **Газ** (ако сензорът ти е в MWh) → `sensor.utility_hub_gas_price`.
- **Вода** → `sensor.utility_hub_water_price`.

Цените са в **EUR**. Валутата на Home Assistant трябва да е EUR (Settings → System → General), иначе
Energy dashboard-ът ще ги откаже.

Часовете на нощната тарифа са в опциите на integration-а. По подразбиране са тези на Електрохолд:
22:00–06:00 зимно време и 23:00–07:00 лятно. Лятното време важи, докато е в сила лятното часово време.

### Цена на зареждане на кола

Карта за зарядна станция, която умножава kWh от сесията по цена, иска цена в €/kWh, която да следва
тарифата и по време на сесията. [`examples/ev_charge_cost.yaml`](examples/ev_charge_cost.yaml) е template
сензор с trigger. Той смята всеки добавен kWh по тарифата, която важи в момента на добавянето му. Сложи го
в `config/packages/` и смени `sensor.ev_charger_session_energy` с kWh сензора на своята зарядна станция.

## Инсталация

Иска Utility Hub ≥ 0.6 и API token от *Настройки → Интеграции* в него.

- **HACS:** *Custom repositories* → този repo, категория *Integration*.
- **Ръчно:** копирай `custom_components/utility_hub` в `config/custom_components/` и рестартирай Home
  Assistant.

Ако Utility Hub работи като app в Home Assistant, integration-ът се появява сам като *Discovered*: натискаш
*Add* и толкова. Иначе: *Settings → Devices & services → Add integration → Utility Hub*. Ако адресът или token-ът се
сменят, използвай *Reconfigure*. Entity-тата се запазват.

## Разработка

```sh
uv venv -p 3.13 .venv && VIRTUAL_ENV=.venv uv pip install pytest-homeassistant-custom-component
.venv/bin/python -m pytest
```

## Лиценз

[AGPL-3.0](LICENSE). Иконата използва глифове от [Material Design Icons](https://pictogrammers.com)
(Apache-2.0).

---

<a id="english"></a>

# Utility Hub for Home Assistant (English)

Custom integration for [Utility Hub](https://github.com/ksabev/utility-hub), the self-hosted dashboard for
household utility bills (electricity, gas, water). It turns what Utility Hub reads from your invoices into
Home Assistant entities. The most important of them are **tariff prices** you can plug straight into the
Energy dashboard.

> The values come from invoices, so they lag reality by up to a month. That's how utilities bill; it's
> still far better than a hand-typed constant.

## Entities

On the **Utility Hub** device:

| Entity | Unit | |
|---|---|---|
| `sensor.utility_hub_electricity_price_day` / `_night` | EUR/MWh | (energy + network) incl. VAT, per tariff zone |
| `sensor.utility_hub_electricity_price_average` | EUR/MWh | invoices ÷ kWh over 12 months |
| `sensor.utility_hub_electricity_price_current` | EUR/MWh | day or night price, whichever applies **now** |
| `…_kwh` twins of all the above, e.g. `sensor.utility_hub_electricity_price_current_kwh` | EUR/kWh | same prices, in the unit people talk in |
| `sensor.utility_hub_electricity_tariff` | `day` / `night` | the current zone, for automations |
| `sensor.utility_hub_gas_price` / `_average` (+ `_kwh`) | EUR/MWh | (gas + distribution + supply) incl. VAT |
| `sensor.utility_hub_water_price` / `_average` | EUR/m³ | all services incl. VAT |
| `sensor.utility_hub_year_cost` | EUR | all bills this year |
| `sensor.utility_hub_last_update`, `binary_sensor.utility_hub_fetch_problem` | | diagnostics |

Each meter gets its own device, named after the meter's name in Utility Hub (a meter called "Main" gives
`sensor.main_last_bill` and so on). Each one has:
- last bill;
- last billed consumption (day/night kWh as attributes);
- cost and consumption this year.

Water accounts also get `binary_sensor.<name>_self_reading`. It is **on** while the self-reading window is
open and nothing has been submitted yet. Attributes: `start`, `end`, `days_left`, `url`.

### Energy dashboard

- **Electricity:** *Use an entity with current price* → `sensor.utility_hub_electricity_price_current`.
  Each hour is costed at its own tariff, so night-time EV charging is cheap and the occasional daytime
  charge isn't.
- **Gas** (if your gas sensor is in MWh) → `sensor.utility_hub_gas_price`.
- **Water** → `sensor.utility_hub_water_price`.

Prices are in **EUR**. Set Home Assistant's currency to EUR (Settings → System → General), or the Energy
dashboard will reject them.

Night tariff hours are an option of the integration. The defaults are Electrohold's: 22:00–06:00 in winter
time and 23:00–07:00 in summer time. Summer hours apply while daylight saving time is in effect.

### EV charging cost

A charger card that multiplies session kWh by a price needs a €/kWh price that follows the tariff, even
mid-session. [`examples/ev_charge_cost.yaml`](examples/ev_charge_cost.yaml) is a trigger-based template
sensor that prices every added kWh at the tariff in effect when it was added. Drop it in
`config/packages/` and replace `sensor.ev_charger_session_energy` with your charger's session-energy
sensor.

## Install

Requires Utility Hub ≥ 0.6 and an API token from its *Настройки → Интеграции* (Settings → Integrations).

- **HACS:** *Custom repositories* → this repository, category *Integration*.
- **Manually:** copy `custom_components/utility_hub` into `config/custom_components/` and restart Home
  Assistant.

If Utility Hub runs as a Home Assistant app, the integration shows up as *Discovered*: press *Add* and
you're done. Otherwise: *Settings → Devices & services → Add integration → Utility Hub*. If the address or token changes,
use *Reconfigure*; entities are kept.

## Development

```sh
uv venv -p 3.13 .venv && VIRTUAL_ENV=.venv uv pip install pytest-homeassistant-custom-component
.venv/bin/python -m pytest
```

## License

[AGPL-3.0](LICENSE). The icon uses glyphs from [Material Design Icons](https://pictogrammers.com)
(Apache-2.0).
