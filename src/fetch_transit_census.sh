#!/usr/bin/env bash
# METRO timetable, ACS vehicle table and block group boundaries.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/raw data/processed
curl -fsSL "https://metro.resourcespace.com/pages/download.php?ref=4835&ext=zip" -o data/raw/gtfs.zip
curl -fsSL "https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-b25044.dat" -o data/raw/b25044.dat
curl -fsSL "https://www2.census.gov/geo/tiger/TIGER2023/BG/tl_2023_48_bg.zip" -o data/raw/bg.zip
