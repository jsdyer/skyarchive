"""Render a source-linked comparison using the rows published in the local catalogue."""
from html import escape
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

BASE = "https://coolcode.ca/skyarchive/"
ROUTE = "pillars-of-creation/"


def pair_link(left, right):
    return "../#" + escape(urlencode({"compare": left, "with": right}))


def publish(dist, records):
    selected = sorted((r for r in records if r["title"] == "M16 · Pillars of Creation"),
                      key=lambda r: (r["date"], r["fields"]["Observation ID"]))
    if not selected:
        raise ValueError("No records for the Pillars of Creation study")
    rows = []
    for r in selected:
        f = r["fields"]
        source = f'<a href="{escape(r["preview"])}">Preview</a>'
        fits = next((link for link in r["links"] if "FITS" in link["label"]), None)
        if fits:
            source += f' · <a href="{escape(fits["url"])}">FITS</a>'
        columns = (f["Instrument"], r["date"], f["Wavelength range"], f["Exposure"])
        rows.append('<tr><th scope="row">' + escape(f["Observation ID"]) + "</th>" +
                    "".join("<td>" + escape(v or "Unreported") + "</td>" for v in columns) +
                    "<td>" + source + "</td></tr>")
    infrared = pair_link("hst_13926_03_wfc3_ir_f110w", "hst_13926_03_wfc3_ir_f160w")
    webb = pair_link("jw02739-o001_t001_nircam_clear-f187n", "jw02739-o002_t001_miri_f770w")
    cross = pair_link("hst_13926_07_wfc3_uvis_f502n", "jw02739-o002_t001_miri_f1500w")
    html = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>Pillars of Creation observations by Hubble and Webb · Sky Archive</title>
<meta name="description" content="Compare six public MAST observations of the Eagle Nebula. See Hubble WFC3 and Webb NIRCam and MIRI exposure times, wavelengths, previews and FITS products.">
<link rel="canonical" href="{BASE}{ROUTE}"><link rel="stylesheet" href="../style.css">
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body class="skyarchive">
<header class="dark"><nav class="wrap"><a href="https://coolcode.ca/">CoolCode.ca</a><a href="../">Sky Archive</a></nav>
<div class="wrap hero"><div><h1>Pillars of Creation</h1><p>Compare Hubble and Webb archive products from two observing programmes in the Eagle Nebula, also known as Messier 16.</p></div></div></header>
<main class="wrap study"><h2>One target across six filters</h2>
<p>Hubble programme 13926 observed this region in 2014 with the visible and infrared channels of Wide Field Camera 3. Webb programme 2739 revisited it in 2022 with NIRCam and MIRI. Start with the wavelength ranges to see which parts of the spectrum each image records.</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="Observation products"><table><thead><tr><th scope="col">MAST observation ID</th><th scope="col">Instrument</th><th scope="col">Start date, UTC</th><th scope="col">Wavelength range</th><th scope="col">Exposure</th><th scope="col">MAST products</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<h2>Choose a pair</h2><ul><li><a href="{infrared}">Compare Hubble’s F110W and F160W infrared observations</a></li><li><a href="{webb}">Compare Webb’s NIRCam and MIRI observations</a></li><li><a href="{cross}">Compare Hubble’s F502N with Webb’s F1500W</a></li></ul>
<p>Each row describes one archive product. Open its preview for a quick look or its FITS link for the science file. The observing dates and exposure times follow the MAST records. Pointing, image scale and processing differ between products.</p>
<p><a href="https://esawebb.org/images/weic2216d/">ESA/Webb’s comparison of the published Hubble and Webb images</a> · <a href="https://science.nasa.gov/asset/webb/pillars-of-creation-miri-image/">NASA’s MIRI image and filter credits</a> · <a href="https://archive.stsci.edu/publishing/data-use">MAST data use and attribution</a></p>
<p><a href="/field-notes/pillars-of-creation-image-and-observations/">Read the field note on tracing a Pillars of Creation image to its observations</a>.</p>
</main></body></html>"""
    folder = dist / ROUTE
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(html, encoding="utf-8")
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in ("", ROUTE):
        ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = BASE + route
    ET.ElementTree(sitemap).write(dist / "sitemap.xml", encoding="utf-8", xml_declaration=True)
