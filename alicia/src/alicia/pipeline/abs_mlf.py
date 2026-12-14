"""Regional Labour Force: modelled labour force estimates by SA4, monthly from January 2012 (DECISIONS E-800).

Table MLF1 of the ABS's Regional Labour Force release (CC BY 4.0) gives, for each SA4 labour market region and month,
employed, unemployed and not-in-the-labour-force persons ('000) by sex and age. The ABS models these from the Labour
Force Survey and administrative data (small area estimation), and recommends them over direct survey estimates for
SA4s. Here they are summed over sex and age. The ABS stopped its direct SA4 tables (and employment by SA4 and industry,
RQ1) from November 2025, so these carry no industry.

The Labour Force regions follow the SA4s, except that Western Australia - Outback (North and South) is one region,
508, which covers 2021 SA4s 510 and 511. Other Territories (901) are not modelled.
"""

from __future__ import annotations

import pandas as pd

from . import schema, store

SOURCE = "abs_mlf"
LICENCE = "CC BY 4.0, Australian Bureau of Statistics"
RELEASE = "oct-2026"  # latest Regional Labour Force release on 14 Dec 2026 (released 26 Nov 2026, data to Oct 2026)
URL = f"https://www.abs.gov.au/statistics/labour/employment-and-unemployment/regional-labour-force/{RELEASE}/MLF1.xlsx"
MEASURES = {"employed": "Employed total", "unemployed": "Unemployed total", "nilf": "Not in the labour force"}
# 2021 SA4s that the Labour Force regions combine.
SA4_TO_REGION = {"510": "508", "511": "508"}


def read(path) -> pd.DataFrame:
    d = pd.read_excel(path, sheet_name="Data 1", header=3)
    cols = {"Month": "month", next(c for c in d.columns if str(c).startswith("Labour market region")): "region"}
    for key, prefix in MEASURES.items():
        cols[next(c for c in d.columns if str(c).startswith(prefix))] = key
    d = d.rename(columns=cols)[list(cols.values())].dropna(subset=["month", "region"])
    d["sa4"] = d["region"].astype(str).str.split(" ").str[0]
    return d.groupby(["sa4", "month"], as_index=False)[list(MEASURES)].sum()


def build() -> pd.DataFrame:
    path = store.download(SOURCE, URL, f"MLF1_{RELEASE}.xlsx", LICENCE)
    d = read(path).melt(id_vars=["sa4", "month"], var_name="measure", value_name="value")
    panel = schema.make(
        pd.DataFrame(
            {
                "measure": d["measure"],
                "unit": "persons '000",
                "industry_scheme": "none",
                "industry_level": "total",
                "industry_code": "",
                "industry_label": "",
                "geo_level": "SA4",
                "geo_code": d["sa4"],
                "period_type": "month",
                "period": pd.to_datetime(d["month"]),
                "value": d["value"],
                "vintage": f"Regional Labour Force, {RELEASE}",
            }
        ),
        source=SOURCE,
        adjustment="original",
        breakdown="",
    )
    store.write_panel(panel, SOURCE, "sa4_month")
    return panel
