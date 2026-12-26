# Houston Hot Grocery (earlier pilot)

**How long do Houstonians without a car stand and walk in the heat to buy groceries, and where would shade help most?** Built entirely on public data.

Status: pilot. One neighbourhood (Fifth Ward), one timetable, one very hot day.

## What the pilot shows

A grocery round trip by bus means roughly **35 to 41 minutes outdoors**. How that splits depends on how far people will walk:

![Walking and waiting minutes](../figures/walk_vs_wait.png)

- **If people take the quickest trip, walking is most of the exposure (78%).** Shelters alone would miss most of it; shaded walking routes matter too.
- **If they avoid walks over 400 m, waiting becomes the larger part (54%)**, and 11% of the modelled trips are no longer possible within the search limits.
- **Leaving at another time barely changes the minutes outdoors, but it changes the heat.** On 21 August 2024 the heat index at Hobby Airport was about 100 °F at 8 am and 116 °F at 4 pm.

![Pilot map](../figures/pilot_map.png)

The pilot area has about 1,560 car-free households (± 330), 20% of all households there. Rows in the first chart cover only the trips that are possible under each limit, so they are not exactly the same set of trips.

## How it works

1. Up to 12 street junctions per block group stand in for homes.
2. A trip leaves every 15 minutes from 8 am to 7 pm, goes to whichever listed store is quickest to reach, shops for 45 minutes and returns.
3. Routes use METRO's timetable (Connection Scan Algorithm) and real street distances at 1.2 m/s. The search was checked against a separate brute-force version: 8 searches, 31,892 stop arrival times, no differences.
4. Outdoor time is walking plus waiting. Results are weighted by car-free households.

Waiting assumes people go straight to the stop. If they check the timetable and arrive at most 5 minutes early, walking is 58% to 80% of outdoor time.

## Read this before using the numbers

- These are **modelled trips, not observed ones**. They show potential exposure, not what people do.
- The timetable is from late 2026 and is run on schedule; the hot day is in 2024. Late buses would add waiting.
- The heat index is for shade at an airport. Direct sun and pavement feel hotter.
- Stores are large chains matched by name. Independent supermarkets are missed, and some chain records may be out of date.
- Sidewalk quality and existing shade are not included. **Shelter data is not in yet**, so there is no list of stops to shade so far.
- Small-area car ownership figures have wide margins of error.

## Next

1. Add METRO shelter locations and spot-check them in street imagery.
2. Rank stops and walking routes by heat exposure removed per shaded location.
3. Extend from the pilot to the whole METRO area.

## Run it (from the repository root)

```bash
pip install -r requirements.txt
bash src/fetch_transit_census.sh
python src/fetch_weather.py 2024
python src/fetch_overture.py
python src/build_base.py
python src/build_households.py
for c in main fixed short_access very_short_access no_small; do python src/model.py $c; done
python src/figures.py
```

`fixed` keeps each home on its usual store; `no_small` drops La Michoacana and Target. Both give nearly the same split as `main`.

## Data

[METRO GTFS](https://www.ridemetro.org/about/business-to-business/developer-portal) · [ACS 2019–2023 table B25044 and TIGER/Line](https://www.census.gov/) · [NOAA ISD](https://registry.opendata.aws/noaa-isd/) · [Overture Maps](https://overturemaps.org/) places and streets (streets © OpenStreetMap contributors, ODbL)

Text and figures: CC BY 4.0 (see [LICENSE](../LICENSE)). Source data keeps its own licences.
