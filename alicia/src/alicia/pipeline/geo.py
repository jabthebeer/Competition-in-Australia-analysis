"""Postcodes to ABS statistical areas (ASGS Edition 3, 2021 boundaries).

Registers record Australia Post postcodes. The ABS correspondences (data.gov.au, "ASGS 2021
correspondences", CC BY 4.0) give, for each postcode, the population-weighted share falling in each
SA2, SA3, SA4, GCCSA and LGA (RATIO_FROM_TO). ``apportion`` uses those shares to move postcode-level
counts to statistical areas; results are fractional and labelled "apportioned from postcodes".
Population weights stand in for business locations, which is an approximation.

``sa4_lga`` builds the SA4 to council (LGA 2021) correspondence for the Industry lens (DECISIONS E-800). The ABS
publishes no direct SA4-LGA file, so it sums 2021 Census usual-resident counts over mesh blocks, the unit both
geographies are built from: the ASGS allocation files give each mesh block's SA4 and LGA, and Mesh Block Counts,
2021 its people. The result is exact for 2021 residents, not an approximation from larger areas.
"""

from __future__ import annotations

import io
import zipfile

import pandas as pd

from . import schema, store

SOURCE = "abs_asgs"
ZIP = "asgs2021correspondences.zip"
URL = (
    "https://data.gov.au/data/dataset/2c79581f-600e-4560-80a8-98adb1922dfc/resource/"
    "33d822ba-138e-47ae-a15f-460279c3acc3/download/asgs2021correspondences.zip"
)
LICENCE = "CC BY 4.0, Australian Bureau of Statistics"
FILES = {
    "SA2": ("CG_POSTCODE_2021_SA2_2021.xlsx", "SA2_CODE_2021", "SA2_NAME_2021"),
    "SA3": ("CG_POSTCODE_2021_SA3_2021.xlsx", "SA3_CODE_2021", "SA3_NAME_2021"),
    "SA4": ("CG_POSTCODE_2021_SA4_2021.xlsx", "SA4_CODE_2021", "SA4_NAME_2021"),
    "GCCSA": ("CG_POSTCODE_2022_GCCSA_2021.xlsx", "GCCSA_CODE_2021", "GCCSA_NAME_2021"),
    "LGA": ("CG_POSTCODE_2021_LGA_2021.xlsx", "LGA_CODE_2021", "LGA_NAME_2021"),
}


ALLOC = (
    "https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs/"
    "edition-3-july-2021-june-2026/access-and-downloads/allocation-files/"
)
MB_FILES = {
    "mb": (ALLOC + "MB_2021_AUST.xlsx", "MB_2021_AUST.xlsx"),
    "lga": (ALLOC + "LGA_2021_AUST.xlsx", "LGA_2021_AUST.xlsx"),
    "counts": (
        "https://www.abs.gov.au/census/guide-census-data/mesh-block-counts/2021/Mesh%20Block%20Counts%2C%202021.xlsx",
        "mesh_block_counts_2021.xlsx",
    ),
}
SA4_LGA = store.PROCESSED / "geo" / "sa4_lga_2021.csv"


def mesh_blocks() -> pd.DataFrame:
    """One row per 2021 mesh block: its SA4, LGA, state, area and usual residents (Census 2021)."""
    paths = {k: store.download(SOURCE, url, name, LICENCE) for k, (url, name) in MB_FILES.items()}
    mb = pd.read_excel(paths["mb"], dtype=str, usecols=["MB_CODE_2021", "SA4_CODE_2021", "SA4_NAME_2021"])
    lga = pd.read_excel(
        paths["lga"],
        dtype={"MB_CODE_2021": str, "LGA_CODE_2021": str, "LGA_NAME_2021": str, "STATE_CODE_2021": str},
        usecols=["MB_CODE_2021", "LGA_CODE_2021", "LGA_NAME_2021", "STATE_CODE_2021", "AREA_ALBERS_SQKM"],
    )
    # The counts workbook splits states over sheets "Table 1", "Table 1.1", ...; headers are on row 7.
    sheets = pd.read_excel(paths["counts"], sheet_name=None, header=6, dtype={"MB_CODE_2021": str})
    counts = pd.concat(
        [t[["MB_CODE_2021", "Person"]] for name, t in sheets.items() if name.startswith("Table")], ignore_index=True
    )
    counts = counts[counts["MB_CODE_2021"].str.fullmatch(r"\d{11}", na=False)]
    out = mb.merge(lga, on="MB_CODE_2021", how="inner").merge(counts, on="MB_CODE_2021", how="left")
    out["Person"] = pd.to_numeric(out["Person"], errors="coerce").fillna(0)
    return out


def build_sa4_lga(mb: pd.DataFrame | None = None) -> pd.DataFrame:
    """SA4 x LGA (2021) with residents and area in each pair, and each pair's share of the LGA and of the SA4.

    ``share_of_lga`` is by residents, or by area for an LGA with no residents (unincorporated areas, the
    "no usual address" and "migratory" codes are dropped). ``main_sa4`` marks the SA4 holding most of an LGA.
    """
    mb = mesh_blocks() if mb is None else mb
    # Drop the "No usual address", "Migratory - Offshore - Shipping" and "Outside Australia" codes: not places.
    mb = mb[~mb["LGA_NAME_2021"].str.startswith(("No usual address", "Migratory", "Outside Australia"))]
    keys = ["SA4_CODE_2021", "SA4_NAME_2021", "LGA_CODE_2021", "LGA_NAME_2021", "STATE_CODE_2021"]
    g = mb.groupby(keys, as_index=False).agg(persons=("Person", "sum"), area_sqkm=("AREA_ALBERS_SQKM", "sum"))
    lga_p = g.groupby("LGA_CODE_2021")["persons"].transform("sum")
    lga_a = g.groupby("LGA_CODE_2021")["area_sqkm"].transform("sum")
    sa4_p = g.groupby("SA4_CODE_2021")["persons"].transform("sum")
    g["share_of_lga"] = (g["persons"] / lga_p).where(lga_p > 0, g["area_sqkm"] / lga_a)
    g["share_of_sa4"] = (g["persons"] / sa4_p).where(sa4_p > 0, 0.0)
    top = g.groupby("LGA_CODE_2021")["share_of_lga"].transform("max")
    g["main_sa4"] = g["share_of_lga"].eq(top) & ~g.duplicated(["LGA_CODE_2021", "share_of_lga"])
    g = g[(g["persons"] > 0) | (lga_p == 0)]
    out = g.rename(
        columns={
            "SA4_CODE_2021": "sa4_code",
            "SA4_NAME_2021": "sa4_name",
            "LGA_CODE_2021": "lga_code",
            "LGA_NAME_2021": "lga_name",
        }
    )
    out["state"] = out.pop("STATE_CODE_2021").map(schema.STATE_CODES).fillna("OT")  # 9: Other Territories
    out = out[
        [
            "state",
            "lga_code",
            "lga_name",
            "sa4_code",
            "sa4_name",
            "persons",
            "area_sqkm",
            "share_of_lga",
            "share_of_sa4",
            "main_sa4",
        ]
    ]
    out = out.sort_values(["lga_code", "share_of_lga"], ascending=[True, False]).reset_index(drop=True)
    out["persons"] = out["persons"].astype(int)
    out = out.round({"area_sqkm": 2, "share_of_lga": 4, "share_of_sa4": 4})
    SA4_LGA.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(SA4_LGA, index=False)
    return out


def sa4_lga() -> pd.DataFrame:
    """The SA4-LGA table, read from ``data/processed/geo/`` (built on first use)."""
    if SA4_LGA.exists():
        return pd.read_csv(SA4_LGA, dtype={"lga_code": str, "sa4_code": str})
    return build_sa4_lga()


def build() -> pd.DataFrame:
    path = store.download(SOURCE, URL, ZIP, LICENCE)
    parts = []
    with zipfile.ZipFile(path) as z:
        for level, (name, code_col, name_col) in FILES.items():
            df = pd.read_excel(io.BytesIO(z.read(name)), dtype=str)
            pc_col = next(c for c in df.columns if c.startswith("POSTCODE"))
            parts.append(
                pd.DataFrame(
                    {
                        "postcode": df[pc_col].str.zfill(4),
                        "level": level,
                        "code": df[code_col],
                        "name": df[name_col],
                        "ratio": pd.to_numeric(df["RATIO_FROM_TO"]),
                        "quality": df.get("OVERALL_QUALITY_INDICATOR", ""),
                    }
                )
            )
    out = pd.concat(parts, ignore_index=True).dropna(subset=["ratio"])
    d = store.PROCESSED / "geo"
    d.mkdir(parents=True, exist_ok=True)
    out.to_parquet(d / "postcode_2021_to_asgs.parquet", index=False)
    build_sa4_lga()
    return out


def concordance() -> pd.DataFrame:
    path = store.PROCESSED / "geo" / "postcode_2021_to_asgs.parquet"
    return pd.read_parquet(path) if path.exists() else build()


def apportion(panel: pd.DataFrame, level: str) -> pd.DataFrame:
    """Move POA (postcode) rows of a panel to an ASGS level using population shares."""
    if level not in FILES:
        raise ValueError(f"level must be one of {sorted(FILES)}")
    poa = panel[panel["geo_level"] == "POA"]
    c = concordance()
    c = c[c["level"] == level][["postcode", "code", "ratio"]]
    m = poa.merge(c, left_on="geo_code", right_on="postcode", how="inner")
    m["value"] = m["value"] * m["ratio"]
    keys = [k for k in schema.COLUMNS if k not in ("value", "geo_level", "geo_code", "adjustment")]
    out = m.groupby([*keys, "code"], dropna=False, observed=True)["value"].sum().reset_index()
    out = out.rename(columns={"code": "geo_code"}).assign(geo_level=level, adjustment="apportioned from postcodes")
    return schema.make(out)
