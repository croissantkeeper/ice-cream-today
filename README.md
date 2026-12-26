# Will the ice cream make it home?

Two pages:

- **`bcs/`: Will it make it home?** Ice cream, iced coffee and hot coffee in Bryan and College Station, Texas. One bar per hour shows when to go; walking, biking, driving and the bus are compared side by side. Uses today's National Weather Service forecast.
- **`web/`: Ice cream countdown.** Metro Phoenix, with bus timetables. The rest of this file is mostly about this one.

Live: <https://croissantkeeper.github.io/ice-cream-today/> and <https://croissantkeeper.github.io/ice-cream-today/web/>

For the Bryan and College Station page, `src/build_bcs.py` and then `src/bcs_coffee.py` make `bcs/town.json`, `src/bcs_bus.py` turns the two bus timetables into `bcs/bus.json` (checked by `tests/bus.test.mjs`), `src/bcs_scene.js` is bundled into `bcs/scene.js` (three.js, MIT, see `bcs/LICENSE-three.txt`), and `node tests/bcs.test.mjs` checks its walking distances against scipy and its melting times against two published studies. The method, sources and limits are in [docs/how-it-works.md](docs/how-it-works.md). The raw files go in `data/raw/bcs/`; there is no download script for them yet.

## Phoenix page

An ice cream countdown for people without a car in metro Phoenix. Pick a home, a store and a time, and see whether a pint gets home by bus or on foot hard, soft or as soup.

**The melting speed is an estimate based on published lab tests**, explained in [docs/how-it-works.md](docs/how-it-works.md). The page has a field to replace it with your own measurement.

## Data

| What | Version |
|---|---|
| Valley Metro timetable | Updated 21 December 2026 |
| Hourly temperature, Phoenix airport (NOAA GHCNh) | 2026, up to 21 December |
| Stores and streets (Overture Maps; streets © OpenStreetMap contributors) | 16 December 2026 release |
| Car-free households (ACS table B25044) | 2020-2024 |

## Limits

- One stand-in home per block group and at most three large chain stores for each.
- Buses run on time, using the winter timetable all year. Walks are at most 800 m to or from a stop, or 1,600 m door to door.
- No direct sun. Bus cabins are taken as 75 °F.
- It says whether ice cream melts, not whether food is safe to eat.

## Files

- `web/`: the page and its data. Serve it with `python -m http.server` from that folder.
- `src/phoenix_test.py 800`: routes home from every store. Expects the raw files in `data/raw/phx/`; there is no download script for them yet.
- `src/build_web_data.py`: packs the results for the page.
- `docs/houston-pilot.md`: the earlier Houston heat pilot.

Text and figures: CC BY 4.0 (see [LICENSE](LICENSE)). Source data keeps its own licences.
