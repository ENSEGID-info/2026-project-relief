#Martin BERTHET#

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import pyogrio
from matplotlib.patches import Patch

def lire_bassin(chemin_contour_bassin: str, vallee: str) -> gpd.GeoDataFrame:
    """Lire le shapefile et garder uniquement la vallée demandée (Lambert 93)."""
    bassins = gpd.read_file(chemin_contour_bassin).to_crs("EPSG:2154")#lire le document et crs(EPSG:2154) indique qu'il est en coordonnees lambert 
    bassin = bassins[bassins["vallee"] == vallee]#selectionne le bassin qui correspond au valee sohuaité et l'enregistre dans l'objet bassin
    return bassin
    


import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import pyogrio
from matplotlib.patches import Patch

CRS = 2154  # Lambert-93 en metres


def clean(gdf):
    gdf = gdf.to_crs(epsg=CRS)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    gdf["geometrie"] = gdf.geometry.make_valid()
    return gdf


from pathlib import Path

folder = Path(r"H:\TD_info\donnees\Relief\donnees_originales")
topage_path = folder / "TRONCON_HYDROGRAPHIQUE.shp"

def load(path, layer=None):
    """Load a local file (e.g. the handmade gpkg)."""
    return clean(gpd.read_file(path, layer=layer))

def load_topage_zone(topage_path, layers, reference, margin=2000, clip=True):
    """
    Extract from BD TOPAGE only the area covered by `reference` (a GeoDataFrame).

    topage_path : e.g. "zip://BD_TOPAGE.zip!dir/BD_TOPAGE.gpkg"
                  (or "zip://BD_TOPAGE.zip!dir/layer.shp" for shapefiles)
    layers      : list of layer names (lines and/or water surfaces).
                  For shapefiles, pass [None].
    reference   : GeoDataFrame defining the area of interest (in CRS 2154)
    margin      : buffer in metres around the reference (keep it > `tolerance`)
    clip        : cut features exactly to the buffered area
    Returns a GeoDataFrame in EPSG:2154.
    """
    mask = reference.geometry.buffer(margin).union_all()  # .unary_union on GeoPandas < 1.0
    mask_gs = gpd.GeoSeries([mask], crs=CRS)

    parts = []
    for layer in layers:
        layer_crs = pyogrio.read_info(topage_path, layer=layer)["crs"]
        bbox = tuple(mask_gs.to_crs(layer_crs).total_bounds)  # bbox must be in the layer's CRS
        gdf = gpd.read_file(topage_path, layer=layer, bbox=bbox)
        if gdf.empty:
            continue
        gdf = clean(gdf)
        if clip:
            gdf = gpd.clip(gdf, mask)
        parts.append(gdf)

    if not parts:
        return gpd.GeoDataFrame(geometry=[], crs=CRS)
    return gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs=CRS)


def split_by_type(gdf):
    lines = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])]
    polys = gdf[gdf.geom_type.isin(["Polygon", "MultiPolygon"])]
    return lines, polys


def diff_lines(l1, l2, tolerance):
    """Parts of each line layer farther than `tolerance` from the other."""
    if l1.empty or l2.empty:
        return l1.geometry, l2.geometry
    buf1 = l1.geometry.union_all().buffer(tolerance)
    buf2 = l2.geometry.union_all().buffer(tolerance)
    only1 = l1.geometry.difference(buf2)
    only2 = l2.geometry.difference(buf1)
    return only1[~only1.is_empty], only2[~only2.is_empty]


def diff_polygons(p1, p2, min_area):
    """Areas present in one polygon layer only, slivers removed."""
    if p1.empty or p2.empty:
        return p1.geometry, p2.geometry
    u1 = p1.geometry.union_all()
    u2 = p2.geometry.union_all()
    only1 = gpd.GeoSeries([u1.difference(u2)], crs=CRS).explode(index_parts=False)
    only2 = gpd.GeoSeries([u2.difference(u1)], crs=CRS).explode(index_parts=False)
    only1 = only1[only1.area >= min_area]
    only2 = only2[only2.area >= min_area]
    return only1, only2


def superpose_maps(handmade_path, topage_path, topage_layers,
                   handmade_layer=None, tolerance=20, min_area=100, margin=2000):
    """
    handmade_path : the homemade gpkg
    topage_path   : path to the BD TOPAGE file (zip:// syntax accepted)
    topage_layers : list of BD TOPAGE layers to read (lines and/or surfaces)
    tolerance     : metres (lines). min_area: m² (polygons). margin: metres.
    """
    g1 = load(handmade_path, layer=handmade_layer)
    g2 = load_topage_zone(topage_path, topage_layers, reference=g1, margin=margin)

    l1, p1 = split_by_type(g1)
    l2, p2 = split_by_type(g2)

    line_only1, line_only2 = diff_lines(l1, l2, tolerance)
    poly_only1, poly_only2 = diff_polygons(p1, p2, min_area)

    fig, ax = plt.subplots(figsize=(10, 10))

    # Background: both maps in light grey
    for g in (p1, p2):
        if not g.empty:
            g.plot(ax=ax, facecolor="whitesmoke", edgecolor="lightgrey", linewidth=0.3)
    for g in (l1, l2):
        if not g.empty:
            g.plot(ax=ax, color="lightgrey", linewidth=0.5)

    # Differences on top
    if len(poly_only1): poly_only1.plot(ax=ax, color="red", alpha=0.5)
    if len(poly_only2): poly_only2.plot(ax=ax, color="blue", alpha=0.5)
    if len(line_only1): line_only1.plot(ax=ax, color="red", linewidth=1.5)
    if len(line_only2): line_only2.plot(ax=ax, color="blue", linewidth=1.5)

    ax.legend(handles=[
        Patch(color="red", label="Réseau extrait"),
        Patch(color="blue", label="Réseau BD_TOPO"),
    ])
    ax.set_title("Différences de mapping : bleu ressort=erreur")
    plt.show()

    return {
        "handmade": g1, "official": g2,   # the extracted GeoDataFrames
        "lines_handmade_only": line_only1, "lines_official_only": line_only2,
        "polys_handmade_only": poly_only1, "polys_official_only": poly_only2,
    }

res = superpose_maps(
    r"H:\TD_info\donnees\Relief\donnees_calculees\reseau_hydrographique_haute_soule.gpkg",  
    topage_path,
    topage_layers=[None],
)
official = res["official"]   # GeoDataFrame of the official network, cut to your area