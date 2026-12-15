#Martin BERTHET#


def superpose_maps(reseau_hydrographique : gpd.GeoDataFrame, chemin_BD_TOPAGE : str) -> Carte_des_diffs : gpd.GeoDataFrame
    """Superpose les réseaux hydrographiques et met en évidence les différences.
   
    Parameters
    ----------
    reseau_hydrographique : gpd.GeoDataFrame
        chemin du réseau hydro
    CoursEau_Topage2023 : str
        lignes extraites du réseau hydro du MNT
       
#Le programme parcourt les lignes de réseau et enregistre les différences de vecteur. Il peut reconstruire une carte où ces différences sont soulignées.
       
    Returns
    -------
    Carte_des_diffs : gpd.GeoDataFrame
        superposition des deux réseaux, liste des lignes différentes
    """
    pass

import geopandas as gpd 

def superpose_maps(geod1,geod2):
    import BD_TOPAGE
    import reseau_hydrographique
    
    geod1 = gpd.read_file(BD_TOPAGE.get_path("reseau_hydro"))
    geod2 = gpd.read_file(reseau_hydrographique.get_path("reseau_hydrographique"))
    geod1temoin=geod1
    diff = geod1.overlay(geod2, how='symmetric_difference')
    
    ax = diff.plot(cmap='tab10')
    geod1.plot(ax=ax, facecolor='none', edgecolor='k');
    geod2.plot(ax=ax, facecolor='none', edgecolor='k');
    geod1temoin.plot(ax=ax, facecolor='none', edgecolor='k');

#%%


import geopandas as gpd
import matplotlib.pyplot as plt

CRS = 2154  # Lambert-93, in metres


def load(path):
    gdf = gpd.read_file(path).to_crs(epsg=CRS)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    gdf["geometry"] = gdf.geometry.make_valid()
    return gdf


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


def superpose_maps(path1, path2, tolerance=20, min_area=100):
    """tolerance: metres (lines). min_area: m² (polygons)."""
    g1, g2 = load(path1), load(path2)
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

    # Legend with manual handles (reliable for mixed geometries)
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(color="red", label="Handmade only"),
        Patch(color="blue", label="Official only"),
    ])
    ax.set_title("Differences between the two hydrographic networks")
    plt.show()

    return {
        "lines_handmade_only": line_only1, "lines_official_only": line_only2,
        "polys_handmade_only": poly_only1, "polys_official_only": poly_only2,
    }