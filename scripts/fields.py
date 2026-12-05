"""Curated MAST selections and limits. See README for refresh steps."""

PRODUCT_LIMIT = 85
OBSERVATION_LIMIT = 12
SAMPLE_SIZE = 6
EXAMPLES = ["Andromeda", "Orion", "Tarantula", "Pillars", "Whirlpool", "Horsehead", "Crab", "Webb"]

PILLARS = "M16 · Pillars of Creation"
PILLAR_IDS = (
    "hst_13926_07_wfc3_uvis_f502n", "hst_13926_03_wfc3_ir_f110w", "hst_13926_03_wfc3_ir_f160w",
    "jw02739-o002_t001_miri_f770w", "jw02739-o002_t001_miri_f1500w", "jw02739-o001_t001_nircam_clear-f187n",
)
TARGETS = {
    "M31 · Andromeda Galaxy": "target_name='M31' AND obs_collection='HLA'",
    "M42 · Orion Nebula": "target_name='M42' AND obs_collection='HST'",
    "NGC 3132 · Southern Ring Nebula": "target_name='NGC-3132' AND obs_collection='JWST' AND calib_level=3",
    "NGC 3324 · Cosmic Cliffs": "target_name='NGC-3324' AND obs_collection='JWST' AND calib_level=3",
    "30 Doradus · Tarantula Nebula": (
        "s_ra > 84.60 AND s_ra < 84.80 AND s_dec > -69.2 AND s_dec < -69.00 "
        "AND obs_collection='JWST' AND calib_level=3"
    ),
    PILLARS: "obs_id IN (" + ", ".join(f"'{identifier}'" for identifier in PILLAR_IDS) + ")",
}

# Pointing-centre windows in degrees. These sample products near the field,
# including subregions and offset pointings. The MAST target label stays visible.
FIELDS = {
    "M1 · Crab Nebula": (83.63, 22.014, "JWST"),
    "M51 · Whirlpool Galaxy": (202.47, 47.196, "JWST"),
    "M57 · Ring Nebula": (283.396, 33.03, "JWST"),
    "M104 · Sombrero Galaxy": (189.998, -11.623, "JWST"),
    "M74 · Phantom Galaxy": (24.174, 15.783, "JWST"),
    "M82 · Cigar Galaxy": (148.969, 69.679, "JWST"),
    "M87 · Virgo A": (187.706, 12.391, "JWST"),
    "NGC 1300 · Barred spiral": (49.92, -19.411, "HLA"),
    "NGC 1365 · Great Barred Spiral": (53.402, -36.14, "JWST"),
    "NGC 1514 · Crystal Ball Nebula": (62.337, 30.775, "JWST"),
    "NGC 604 · Triangulum star nursery": (23.46, 30.78, "JWST"),
    "NGC 346 · Small Magellanic Cloud": (14.77, -72.176, "JWST"),
    "NGC 6543 · Cat’s Eye Nebula": (269.639, 66.634, "HLA"),
    "IC 434 · Horsehead Nebula": (85.246, -2.458, "JWST"),
    "NGC 6302 · Butterfly Nebula": (258.435, -37.104, "HLA"),
    "NGC 7293 · Helix Nebula": (337.41, -20.84, "HLA"),
    "M17 · Omega Nebula": (275.2, -16.18, "HLA"),
    "M27 · Dumbbell Nebula": (299.9, 22.72, "HLA"),
    "NGC 602 · Small Magellanic Cloud": (22.38, -73.55, "JWST"),
    "NGC 104 · 47 Tucanae": (6.024, -72.081, "HLA"),
    "NGC 5139 · Omega Centauri": (201.697, -47.48, "JWST"),
    "M13 · Hercules Cluster": (250.423, 36.461, "HLA"),
    "NGC 7319 · Stephan’s Quintet": (339.015, 33.975, "HLA"),
    "SMACS 0723 · Webb deep field": (110.84, -73.454, "JWST"),
    "Abell 2744 · Pandora’s Cluster": (3.588, -30.397, "JWST"),
    "NGC 4038 · Antennae Galaxies": (180.47, -18.87, "HLA"),
    "NGC 2244 · Rosette Cluster": (97.98, 4.94, "HLA"),
    "IC 348 · Perseus star cluster": (56.13, 32.16, "JWST"),
    "NGC 1333 · Perseus star nursery": (52.3, 31.32, "JWST"),
    "SN 1987A · Supernova remnant": (83.866, -69.27, "JWST"),
}
for name, (ra, dec, collection) in FIELDS.items():
    TARGETS[name] = (
        f"s_ra BETWEEN {ra-.045:.4f} AND {ra+.045:.4f} AND s_dec BETWEEN {dec-.035:.4f} AND {dec+.035:.4f} "
        f"AND obs_collection='{collection}'"
        + (" AND calib_level=3" if collection == "JWST" else "")
        + " AND dataproduct_type='image'"
    )
TARGETS["M74 · Phantom Galaxy"] += " AND target_name='NGC-628'"
