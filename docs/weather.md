# Growth and weather

## Grass type

Each zone starts with values for its grass type. They are estimates, not measurements of your lawn, and you can change all of them on the **Zones** page. Growth starts, peaks and stops at the three temperatures.

| Grass type | Starts / best / stops (°C) | Peak growth (mm per day) | Target cut height (mm) |
|---|---|---|---|
| Kentucky bluegrass | 4 / 20 / 33 | 4.0 | 65 |
| Perennial ryegrass | 4 / 20 / 33 | 5.5 | 55 |
| Tall fescue | 5 / 22 / 35 | 5.5 | 75 |
| Fine fescue | 4 / 18 / 31 | 3.0 | 65 |
| Cool-season mix | 4 / 20 / 33 | 4.5 | 65 |
| Bermuda / couch | 12 / 31 / 42 | 5.0 | 30 |
| Zoysia | 12 / 30 / 41 | 2.5 | 40 |
| St. Augustine / buffalo | 12 / 30 / 40 | 4.5 | 60 |
| Kikuyu | 9 / 27 / 39 | 7.0 | 45 |
| Centipede | 13 / 30 / 40 | 2.0 | 45 |

Set **Target cut height** to the height at which your mower cuts. The growth target is 30% of it unless you enter another value. Above 50%, the page warns you, because one cut would then remove more than a third of the leaf.

## How growth is predicted

Every hour, MowSense adds growth that depends on:

- the temperature;
- the sunlight of the past 24 hours, and the **Sun** setting of the zone (full sun, part shade or shade);
- the water in the soil, from rain and evaporation. Turn on **Irrigated** if the soil never gets dry.

If the prediction is off, adjust it instead of guessing each value:

| Setting | Default | Change it |
|---|---|---|
| Growth scale | 1 | Above 1 if the zone grows faster than predicted |
| Drying scale | 1 | Above 1 if the zone dries faster than predicted |

Both are under **Growth model** on the Zones page.

## When the weather blocks mowing

These limits apply to scheduled mows. Change them on the **Settings** page.

| Setting | Default | Meaning |
|---|---|---|
| Wetness is at least | 40 of 100 | Estimated water on the grass from rain and dew |
| Chance of rain is at least | 60% | Highest hourly chance within 3 hours |
| Expected rain is at least | 1 mm | Total within 3 hours |
| Temperature is at most | 2 °C | Now or in the past 3 hours, to protect grass from frost damage |

Current rain always blocks. If it starts to rain during a scheduled mow, the mower goes home.

If a forecast has no chance and no amount of rain, MowSense uses its conditions, such as `rainy`.

## Weather source

**Home Assistant weather entity.** It must have an hourly forecast. Entities with only a daily forecast are refused.

**Open-Meteo.** An online service run by a third party. MowSense sends it your home coordinates, rounded to two decimals, and asks for new values every 15 minutes. It includes solar radiation and evaporation, which most weather entities do not have.

If the weather is missing or older than 2 hours, scheduled mowing stops with the reason `weather_stale`, even if your local sensors still work.

## Local sensors

Under **Local sensors** on the Settings page, your own sensors can replace single values of the weather source:

| Value | Sensor |
|---|---|
| Temperature | `sensor` with a temperature |
| Humidity | `sensor` in % |
| Wind speed | `sensor` with a speed |
| Solar radiation | `sensor` in W/m² or BTU/(h⋅ft²) |
| Rainfall | `sensor` with a total in mm, cm or in, or a rate such as mm/h |
| Raining | `binary_sensor` that is on while it rains |

!!! warning "Rainfall sensors"
    If your rainfall sensor shows a total, **Rainfall sensor shows** must match it:

    - **Rain in the last 24 hours** (the default) is for a total that goes down again as old rain passes out of the 24 hours. It also suits "rain today", which starts again at midnight.
    - **A total that keeps growing** is for a counter that never goes down, except when it starts again from 0. With the other setting, MowSense would take the whole counter for new rain after about a day.

    For a day after Home Assistant starts, MowSense may miss rain that falls while the same amount of older rain leaves the 24-hour total.

If a local sensor has no usable value, MowSense uses the weather source instead and keeps mowing. The Overview page and the attribute `weather_fallbacks` of the status sensor show when this happens.
