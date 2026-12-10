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

