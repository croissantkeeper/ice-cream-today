# How it works

## Melting speed

The page tracks how much heat the ice cream has taken in, as a share of the heat needed to melt it completely:

    share per minute = U × area × (air temperature + 2.5 °C) × 60 / (mass × 195,000 J/kg)

| Input | Value | Where it comes from |
|---|---|---|
| Heat transfer, U | 9.5 W/m²K | Fitted to Warren (2015), below |
| Melting temperature | −2.5 °C | Mix freezing point in Warren (2015): −2.52 ± 0.02 °C |
| Heat to melt from −18 °C | 195 kJ/kg | Our calculation: 62% water (Warren's average is 38.3% solids), about 78% of it frozen, plus about 35 kJ/kg of warming. The last two are assumptions |
| Pint | 300 g, 0.041 m² | Assumed size. That is 634 g/L; Warren's average is 649 g/L |
| 1.5-quart tub, bar | 800 g, 0.075 m²; 70 g, 0.013 m² | Assumed |

### The two studies

**Warren (2015)** put about 80 g of ice cream on a wire screen at 21 °C and weighed what dripped through, for 18 commercial US ice creams. In the products that drained, dripping started after roughly 20 to 30 minutes and levelled off after roughly 75 to 85 (read from Figure 4.2a). We chose U so that the formula finishes in that window. It gives 85 minutes for a cylinder as tall as it is wide. The study does not give the sample's shape; other plausible shapes give 71 to 78 minutes.

**Markowska et al. (2023)** was not used for the fit. About 20 g at 22 °C first dripped after 14 to 15 minutes and had melted completely by 90. The formula finishes at 55 minutes, inside that limit. At the first drip it has taken in 26% of the heat, against 24 to 35% for Warren, so the two studies agree on when dripping starts.

`node tests/bcs.test.mjs` repeats these comparisons.

### What the words mean

| Label | Share of a full melt | Pint at 100 °F | Pint at 47 °F |
|---|---|---|---|
| Still hard | under 15% | up to 9 min | up to 35 min |
| A bit soft | 15 to 40% | 9 to 25 min | 35 to 92 min |
| Half melted | 40 to 70% | 25 to 44 min | 92 to 162 min |
| Soup | over 70% | after 44 min | after 162 min |

These cut-offs are our judgement. In the lab tests, dripping starts at about 25 to 35%.

### What is still uncertain

- Both studies tested small, unwrapped pieces indoors at 21 to 22 °C. A carton at 100 °F is an extrapolation, and nobody has tested this formula on one.
- Brands differ a lot: drip rates in Warren (2015) ran from 0.13 to 1.88 g per minute. Some ice creams hold their shape long after the ice has melted.
- An insulated bag is assumed to block 65% of the heat. We found no study to support a figure.
- Direct sun is not included and would melt it faster.

You can replace the estimate with your own test under "Use your own melt test".

## Weather

- **Today:** the National Weather Service hourly forecast, requested by your browser for one fixed point in College Station. While the page is open it is requested again about every 30 minutes. The page shows when the forecast was issued.
- **Past days:** NOAA hourly records (GHCNh) for 2026 at Easterwood Field. The July day is the median of each hour.

## Trips in Bryan and College Station

- 21 grocery stores and the street network from the Overture Maps release of 16 December 2026.
- Routes are the shortest along streets and paths. Highways are left out for walking and biking. Missing sidewalks, shade, traffic lights and hard crossings are not included.
- Trips allow 15 minutes in the store. Walking is 20 minutes per mile unless you change it; biking is 9 mph.
- Driving ignores traffic and one-way streets and adds 3 minutes for parking. A car parked by day is assumed to start 30 °F hotter than outside and to cool to 75 °F.
- Bus times are the ones you type in. Aggie Spirit and Brazos Transit District schedules are not connected.
- ZIP code results use sample homes weighted by 2020–2024 census household estimates (ACS table B25044). Dorms are not counted.
- Store hours are not checked.

This shows whether ice cream melts, not whether food is safe to eat.

## References

- Warren, M. M. (2015). *Understanding Melt Behavior of Ice Cream: Influence of the Microstructure and Composition on Drip-Through Rate of Ice Cream Products.* PhD dissertation, University of Wisconsin–Madison. [PDF](https://asset.library.wisc.edu/1711.dl/YXGSBY5CAAGZG8K/R/file-ed9d1.pdf)
- Markowska, J., Tyfa, A., Drabent, A., & Stępniak, A. (2023). The Physicochemical Properties and Melting Behavior of Ice Cream Fortified with Multimineral Preparation from Red Algae. *Foods*, 12(24), 4481. [doi:10.3390/foods12244481](https://doi.org/10.3390/foods12244481)
