"""
Group 2 HDB report builder (PBIR) - light theme.
Writes all pages, backgrounds and visuals into group2_hdb_dashboard.Report.

Usage (Power BI must be CLOSED):
    python build_report.py <path to group2_hdb_dashboard.Report> <path to powerbi_kit folder>

Example:
    python docs\\build_report.py group2_hdb_dashboard.Report reports\\powerbi_kit

A backup copy of the .Report folder is made first. Safe to re-run: pages it
created before are replaced, the Validation page keeps its existing visuals.
"""
import json
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path

VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
M = "Measures (2)"

# ---------------------------------------------------------------- helpers
def lit(v):
    """Power BI literal: strings get quotes, bools/numbers are typed."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def props(**kw):
    return [{"properties": {k: (v if isinstance(v, dict) and "expr" in v else lit(v)) for k, v in kw.items() if v is not None}}]


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": M}}, "Property": prop}}


def proj(f, display=None):
    inner = f.get("Column") or f.get("Measure")
    ent = inner["Expression"]["SourceRef"]["Entity"]
    p = {"field": f, "queryRef": f"{ent}.{inner['Property']}", "nativeQueryRef": inner["Property"]}
    if display:
        p["displayName"] = display
    return p


def new_id():
    return uuid.uuid4().hex[:20]


# ---------------------------------------------------------------- visuals
def solid(hex_):
    return {"solid": {"color": lit(hex_)}}


def visual(vtype, x, y, w, h, roles, title=None, title_measure=None, sort=None,
           objects=None, container=None, sync=None, z=0):
    v = {"visualType": vtype}
    if roles:
        v["query"] = {"queryState": {r: {"projections": [proj(f) for f in fs]} for r, fs in roles.items()}}
        if sort:
            f, direction = sort
            v["query"]["sortDefinition"] = {"sort": [{"field": f, "direction": direction}], "isDefaultSort": True}
    if objects:
        v["objects"] = objects
    vco = dict(container or {})
    vco.setdefault("subTitle", props(show=False))
    if title or title_measure:
        text = {"expr": title_measure} if title_measure else lit(title)
        vco["title"] = [{"properties": {"show": lit(True), "text": text}}]
    if vco:
        v["visualContainerObjects"] = vco
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    v["drillFilterOtherVisuals"] = True
    return {"x": x, "y": y, "w": w, "h": h, "z": z, "visual": v}


def heat(measure_ref, low="#FEF3C7", high="#B91C3C"):
    """Matrix cell background: colour scale from low to high on the given measure."""
    rule = {"FillRule": {"Input": measure_ref, "FillRule": {"linearGradient2": {
        "min": {"color": {"Literal": {"Value": f"'{low}'"}}},
        "max": {"color": {"Literal": {"Value": f"'{high}'"}}},
        "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}
    inner = measure_ref["Measure"]
    ref = f'{inner["Expression"]["SourceRef"]["Entity"]}.{inner["Property"]}'
    return [{"properties": {"backColor": {"solid": {"color": {"expr": rule}}}},
             "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref}}]


def matrix(x, y, w, h, rows, cols, value, title, low="#FEF3C7", high="#B91C3C"):
    return visual("pivotTable", x, y, w, h, {"Rows": [rows], "Columns": [cols], "Values": [value]}, title=title,
                  objects={"values": heat(value, low, high)})


def card(x, y, w, h, measure, title=None):
    v = visual("card", x, y, w, h, {"Values": [mea(measure)]},
               objects={"labels": props(labelDisplayUnits=1, fontSize=15),
                        "categoryLabels": props(show=True, fontSize=9)},
               container={"title": props(show=False),
                          "padding": props(top=0, bottom=0, left=4, right=4)})
    v["visual"]["query"]["queryState"]["Values"]["projections"][0]["displayName"] = title or measure
    return v


def chart(vtype, x, y, w, h, cat, vals, title, series=None, sort_desc=True, title_measure=None):
    roles = {"Category": [cat], "Y": vals}
    if series:
        roles["Series"] = [series]
    sort = (vals[0], "Descending") if sort_desc else (cat, "Ascending")
    return visual(vtype, x, y, w, h, roles, title=title, title_measure=title_measure, sort=sort)


SLICERS = [  # sync group, field, x, w, mode
    ("sync_year", col("Date", "Year"), 84, 280, "Between", "Year"),
    ("sync_town", col("Town", "town"), 380, 280, "Dropdown", "Town"),
    ("sync_flat_type", col("Sales", "flat_type"), 676, 280, "Dropdown", "Flat type"),
    ("sync_lease_band", col("Sales", "lease_band"), 972, 292, "Dropdown", "Lease band"),
]


def slicer_strip():
    out = []
    for grp, f, x, w, mode, label in SLICERS:
        out.append(visual("slicer", x, 80, w, 52, {"Values": [f]}, sync=grp,
                          objects={"data": props(mode=mode),
                                   "header": props(show=True, text=label, textSize=9),
                                   "items": [{"properties": {"fontColor": solid("#0F172A"),
                                                             "background": solid("#FFFFFF")}}]}))
    return out


# ---------------------------------------------------------------- pages
def overview():
    return [
        card(88, 148, 218, 62, "Transactions"),
        card(326, 148, 218, 62, "Median Price"),
        card(565, 148, 218, 62, "Median PSM", "Median price/sqm"),
        card(803, 148, 218, 62, "Growth %", "Price/sqm growth since 2017"),
        card(1042, 148, 218, 62, "Real Growth %", "Real growth since 2017 (after CPI)"),
        chart("lineChart", 110, 236, 667, 222, col("Date", "MonthStart"),
              [mea("Median PSM"), mea("Median Real PSM")],
              "Median price/sqm by month: as paid vs inflation-adjusted (Oct 2026 $)", sort_desc=False),
        chart("clusteredBarChart", 823, 236, 433, 222, col("Sales", "flat_type"), [mea("Median PSM")],
              "Median price/sqm by flat type"),
        chart("clusteredColumnChart", 110, 488, 550, 208, col("Date", "Year"), [mea("Transactions")],
              "Transactions by year", sort_desc=False),
        chart("clusteredBarChart", 706, 488, 550, 208, col("Town", "town"), [mea("Median PSM")],
              "Most expensive towns by median price/sqm"),
    ]


def towns(tooltip_page):
    bar = chart("clusteredBarChart", 110, 150, 442, 546, col("Town", "town"), [mea("Growth %")],
                "Growth", title_measure=mea("Title Town Growth"))
    bar["visual"]["visualContainerObjects"]["visualTooltip"] = props(type="ReportPage", section=tooltip_page)
    return [
        bar,
        matrix(598, 150, 658, 262, col("Town", "town"), col("Date", "Year"), mea("Median PSM"),
               "Median price/sqm by town and year", "#DBEAFE", "#1D4ED8"),
        chart("lineChart", 598, 442, 658, 254, col("Date", "MonthStart"), [mea("Rolling 12M Median PSM")],
              "12-month rolling median price/sqm (pick towns in the slicer)", series=col("Town", "town"),
              sort_desc=False),
    ]


def lease_floors():
    return [
        card(88, 148, 377, 62, "Median PSM Lease 90+", "Median price/sqm, 90+ yrs lease"),
        card(485, 148, 377, 62, "Median PSM Lease <60", "Median price/sqm, under 60 yrs lease"),
        card(883, 148, 377, 62, "Very High Floor Premium %", "Very-high-floor premium vs low floors"),
        chart("clusteredColumnChart", 110, 236, 550, 222, col("Sales", "lease_band"), [mea("Median PSM")],
              "Median price/sqm by remaining lease", sort_desc=False),
        visual("scatterChart", 706, 236, 550, 222,
               {"Category": [col("Town", "town")], "X": [mea("Avg Remaining Lease")],
                "Y": [mea("Median PSM")], "Size": [mea("Transactions")]},
               title="Remaining lease vs price/sqm by town"),
        chart("clusteredColumnChart", 110, 488, 550, 208, col("Sales", "storey_band"), [mea("Floor Premium %")],
              "Premium over low floors by storey band", sort_desc=False),
        matrix(706, 488, 550, 208, col("Sales", "lease_band"), col("Sales", "storey_band"), mea("Median PSM"),
               "Median price/sqm: lease band x storey band", "#FEF3C7", "#C2410C"),
    ]


def flat_types():
    return [
        chart("clusteredBarChart", 110, 150, 550, 262, col("Sales", "flat_type"), [mea("Growth %")],
              "Price/sqm growth by flat type"),
        chart("clusteredBarChart", 706, 150, 550, 262, col("Sales", "flat_model"), [mea("Growth %")],
              "Price/sqm growth by flat model"),
        matrix(110, 442, 550, 254, col("Date", "Year"), col("Sales", "flat_type"), mea("Transactions"),
               "Flats sold each year by flat type"),
        visual("treemap", 706, 442, 550, 254,
               {"Group": [col("Sales", "region")], "Details": [col("Sales", "flat_type")], "Values": [mea("Transactions")]},
               title="Popular flat types by region (flats sold)", sort=(mea("Transactions"), "Descending")),
    ]


def textbox(x, y, w, h, paragraphs, title=None):
    paras = [{"textRuns": [{"value": p, "textStyle": {"fontSize": "11pt", "color": "#0F172A"}}]} for p in paragraphs]
    return visual("textbox", x, y, w, h, None, title=title,
                  objects={"general": [{"properties": {"paragraphs": paras}}]})


def benchmark():
    return [
        card(88, 148, 377, 62, "Our Index Latest", "Our index (latest quarter)"),
        card(485, 148, 377, 62, "RPI Rebased Latest", "HDB RPI rebased (latest quarter)"),
        card(883, 148, 377, 62, "Gap Latest", "Gap (index points)"),
        chart("lineChart", 110, 236, 1146, 276, col("Quarter", "quarter"),
              [mea("Our Index"), mea("RPI Rebased")],
              "Our quarterly median vs HDB Resale Price Index (2017-Q1 = 100)", sort_desc=False),
        textbox(110, 542, 433, 154, [
            "Both lines start at 100 in 2017-Q1.",
            "Our simple median follows HDB's official index closely. A small gap is expected: "
            "the RPI adjusts for the mix of flats sold, a median does not.",
        ], title="What the benchmark shows"),
        chart("clusteredColumnChart", 589, 542, 667, 154, col("Quarter", "quarter"), [mea("Gap Pts")],
              "Gap by quarter (our index minus RPI)", sort_desc=False),
    ]


def town_detail():
    return [
        card(88, 148, 278, 62, "Transactions"),
        card(386, 148, 278, 62, "Median Price"),
        card(684, 148, 278, 62, "Median PSM", "Median price/sqm"),
        card(982, 148, 278, 62, "Town Growth Rank", "Growth rank (1 = fastest)"),
        chart("lineChart", 110, 236, 667, 222, col("Date", "MonthStart"),
              [mea("Median PSM"), mea("Median PSM All Towns")], "Town",
              sort_desc=False, title_measure=mea("Title Selected Town")),
        chart("clusteredBarChart", 823, 236, 433, 222, col("Sales", "flat_type"), [mea("Transactions")],
              "Transactions by flat type"),
        visual("tableEx", 110, 488, 1146, 208,
               {"Values": [col("Sales", "month_date"), col("Sales", "block"), col("Sales", "street_name"),
                           col("Sales", "flat_type"), col("Sales", "storey_range"),
                           col("Sales", "floor_area_sqm"), col("Sales", "resale_price")]},
               title="Transactions in this town (newest first)",
               sort=(col("Sales", "month_date"), "Descending")),
        visual("actionButton", 1200, 30, 60, 40, None,
               objects={"icon": props(shapeType="back")},
               container={"visualLink": props(show=True, type="Back")}),
    ]


def tooltip():
    return [
        card(12, 12, 140, 60, "Median PSM", "Median price/sqm"),
        card(168, 12, 140, 60, "Town Growth Rank", "Growth rank"),
        chart("lineChart", 12, 80, 296, 148, col("Date", "Year"), [mea("Median PSM")],
              "Median price/sqm by year", sort_desc=False),
    ]


def validation_extra():
    return [
        card(40, 40, 200, 70, "Transactions"),
        card(260, 40, 200, 70, "Median Price"),
        card(480, 40, 200, 70, "Median PSM"),
        visual("tableEx", 40, 460, 420, 300, {"Values": [col("Sales", "flat_type"), mea("Median PSM")]},
               title="Median price/sqm by flat type (check vs Python)"),
        visual("tableEx", 500, 460, 520, 560,
               {"Values": [col("Town", "town"), mea("Growth %"), mea("Town Growth Rank")]},
               title="Town growth (check vs Python)", sort=(mea("Growth %"), "Descending")),
        visual("tableEx", 1060, 460, 600, 300,
               {"Values": [mea("Latest Quarter With RPI"), mea("Our Index Latest"),
                           mea("RPI Rebased Latest"), mea("Gap Latest")]},
               title="Benchmark latest quarter (check vs quarterly_benchmark.csv)"),
    ]


# ---------------------------------------------------------------- writing
def background(item_name, display_name):
    return {"background": [{"properties": {
        "image": {"image": {
            "name": lit(display_name),
            "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources",
                                                     "PackageType": 1, "ItemName": item_name}}},
            "scaling": lit("Fit")}},
        "transparency": lit(0)}}]}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def write_visuals(page_dir, visuals):
    vdir = page_dir / "visuals"
    for i, v in enumerate(visuals):
        name = new_id()
        write_json(vdir / name / "visual.json", {
            "$schema": VC_SCHEMA,
            "name": name,
            "position": {"x": v["x"], "y": v["y"], "z": v["z"] or i * 1000,
                         "height": v["h"], "width": v["w"], "tabOrder": i * 1000},
            "visual": v["visual"],
        })


def main(report_dir, kit_dir):
    report_dir, kit_dir = Path(report_dir).resolve(), Path(kit_dir).resolve()
    defn = report_dir / "definition"
    if not (defn / "pages").is_dir():
        sys.exit(f"Not a PBIR report folder: {report_dir}")

    backup = report_dir.with_name(report_dir.name + "_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    shutil.copytree(report_dir, backup)
    print("Backup:", backup)

    # register background images
    res_dir = report_dir / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)
    report = json.loads((defn / "report.json").read_text(encoding="utf-8"))
    pkg = next(p for p in report.setdefault("resourcePackages", []) if p["name"] == "RegisteredResources")
    have = {i["name"] for i in pkg["items"]}
    bgs = ["bg_1_overview", "bg_2_towns", "bg_3_lease_floors", "bg_4_flat_types",
           "bg_5_benchmark", "bg_6_town_detail", "bg_tooltip_town"]
    for b in bgs:
        item = f"g2_{b}.png"
        shutil.copy2(kit_dir / f"{b}.png", res_dir / item)
        if item not in have:
            pkg["items"].append({"name": item, "path": item, "type": "Image"})
    theme_src = kit_dir / "HDB_light_theme.json"
    if theme_src.exists():
        theme_item = "HDB_Group2_light.json"
        shutil.copy2(theme_src, res_dir / theme_item)
        if theme_item not in have:
            pkg["items"].append({"name": theme_item, "path": theme_item, "type": "CustomTheme"})
        tc = report.setdefault("themeCollection", {})
        old = tc.get("customTheme", {})
        tc["customTheme"] = {"name": theme_item,
                             "reportVersionAtImport": old.get("reportVersionAtImport",
                                                              {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}),
                             "type": "RegisteredResources"}
        print("Theme: light")
    write_json(defn / "report.json", report)

    pages_meta = json.loads((defn / "pages" / "pages.json").read_text(encoding="utf-8"))
    existing = {}
    for pdir in (defn / "pages").iterdir():
        if pdir.is_dir() and (pdir / "page.json").exists():
            p = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
            existing[p["displayName"]] = pdir

    tooltip_id = existing["Town tooltip"].name if "Town tooltip" in existing else new_id()

    specs = [  # display name, bg, visuals, w, h, extra page props, slicers?
        ("Overview", "bg_1_overview", overview(), 1280, 720, {}, True),
        ("Towns", "bg_2_towns", towns(tooltip_id), 1280, 720, {}, True),
        ("Lease & floors", "bg_3_lease_floors", lease_floors(), 1280, 720, {}, True),
        ("Flat types", "bg_4_flat_types", flat_types(), 1280, 720, {}, True),
        ("Benchmark", "bg_5_benchmark", benchmark(), 1280, 720, {}, True),
        ("Town detail", "bg_6_town_detail", town_detail(), 1280, 720, "drill", True),
        ("Town tooltip", "bg_tooltip_town", tooltip(), 320, 240, "tooltip", False),
    ]

    order = []
    for name, bg, visuals, w, h, kind, with_slicers in specs:
        pdir = existing.get(name)
        if pdir is not None:
            shutil.rmtree(pdir)
            pid = pdir.name
        else:
            pid = tooltip_id if name == "Town tooltip" else new_id()
        pdir = defn / "pages" / pid
        page = {"$schema": PAGE_SCHEMA, "name": pid, "displayName": name,
                "displayOption": "FitToPage", "height": h, "width": w,
                "objects": background(f"g2_{bg}.png", f"{bg}.png")}
        if kind == "drill":
            fname = new_id()
            page["filterConfig"] = {"filters": [{"name": fname, "field": col("Town", "town"),
                                                 "type": "Categorical", "howCreated": "Drillthrough"}]}
            page["pageBinding"] = {"name": new_id(), "type": "Drillthrough",
                                   "parameters": [{"name": new_id(), "boundFilter": fname,
                                                   "fieldExpr": col("Town", "town")}]}
            page["type"] = "Drillthrough"
        elif kind == "tooltip":
            page["pageBinding"] = {"name": new_id(), "type": "Tooltip"}
            page["type"] = "Tooltip"
            page["visibility"] = "HiddenInViewMode"
        write_json(pdir / "page.json", page)
        write_visuals(pdir, (slicer_strip() if with_slicers else []) + visuals)
        order.append(pid)

    # Validation page: keep existing visuals, add checks once, hide it
    if "Validation" in existing:
        vdir = existing["Validation"]
        p = json.loads((vdir / "page.json").read_text(encoding="utf-8"))
        p["visibility"] = "HiddenInViewMode"
        write_json(vdir / "page.json", p)
        if len(list((vdir / "visuals").glob("*"))) <= 1:
            write_visuals(vdir, validation_extra())
        order.append(vdir.name)

    # keep any page you made by hand (e.g. "Map"): add it after the built pages
    built = {name for name, *_ in specs} | {"Validation"}
    for name, pdir in existing.items():
        if name not in built and pdir.exists() and pdir.name not in order:
            order.insert(len(order) - (1 if "Validation" in existing else 0), pdir.name)
    pages_meta["pageOrder"] = order
    pages_meta["activePageName"] = order[0]
    write_json(defn / "pages" / "pages.json", pages_meta)
    print(f"Done: {len(order)} pages written. Open the .pbip in Power BI.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
