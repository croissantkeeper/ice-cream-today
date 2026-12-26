# Will it make it home?

**Ice cream, iced coffee and hot coffee in Bryan and College Station, Texas.** Pick your home and what you're buying. The page says what hour to go, and whether to walk, bike, drive or take the bus.

### [Open the page](https://croissantkeeper.github.io/ice-cream-today/bcs/)

![How to read the page: one bar for each hour you could leave home. Taller bars mean the ice cream gets home less melted. Blue is hard or a bit soft, pink is half melted, brown is soup.](docs/how-to-read.png)

![A pint in a bag at 100°F: still hard 5 minutes after leaving the store, a bit soft at 18, half melted at 35 and soup at 50. The heat, the distance and how it is carried decide the result.](docs/on-the-way-home.png)

## Where the numbers come from

| What | Source |
|---|---|
| Weather | National Weather Service hourly forecast, loaded live |
| Stores, coffee shops, streets, parks | Overture Maps, 16 December 2026 release (streets, parks and water © OpenStreetMap contributors) |
| Buses | Published Aggie Spirit and Brazos Transit District timetables, not live |
| Melting | Fitted to one lab study and checked against another |
| Coffee, and heat from your hand | Rough estimates, not checked against a test |

Method, sources and limits: [docs/how-it-works.md](docs/how-it-works.md).

<details><summary>Rebuild or test it</summary>

- `src/build_bcs.py`, then `src/bcs_coffee.py`: streets, stores and coffee shops (`bcs/town.json`). The raw files go in `data/raw/bcs/`; there is no download script for these yet.
- `src/bcs_bus.py`: bus timetables (`bcs/bus.json`). Download steps are at the top of the file. The Aggie Spirit timetable ends on 11 May 2027.
- `src/bcs_base.py`, then `src/bcs_map.py`: map colors and names (`bcs/map.json`).
- `src/bcs_scene.js`: the 3D scene, bundled into `bcs/scene.js` with three.js (MIT, see `bcs/LICENSE-three.txt`).
- `src/bcs_figures.cjs`: the two pictures above, drawn with the page's own scene and model.
- `node tests/bcs.test.mjs` checks walking distances and melting; `node tests/bus.test.mjs` checks bus trips.

</details>

## Phoenix page

**[Ice cream countdown](https://croissantkeeper.github.io/ice-cream-today/web/)** for people without a car in metro Phoenix. Pick a home, a store and a time, and see whether a pint gets home by bus or on foot hard, soft or as soup.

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
