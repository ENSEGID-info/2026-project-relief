#Martin BERTHET#

import geopandas as gpd 
import pandas as pd 
import numpy as np 
import rasterio 
import topotoolbox as tt 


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

