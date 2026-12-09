#Freia CHERIT*
#Extraction des données de tronçons de cours d’eau et carte des ordres de Strahler#

import geopandas as gpd 
import pandas as pd 
import numpy as np 
import rasterio as ra
import topotoolbox as tt 

def tab_troncon(calcul_ordres, calculer_altitudes, calculer_longueur_reseau):
    lignes=[]
    for index, troncon in reseau_hydrographique.iterrows():
        alt_max, alt_min = calculer_altitudes(troncon.geometry)
        longueur=troncon.geometry.lenght
        pente = (alt_max-alt_min)/longueur if longueur > 0 else np.nan
        lignes.append({"longueur": longueur, "pente": pente})
    tab=pd.Data.Frame(lignes, index=reseau_hydrographique.index)
    tab["ordre_strahler"]=calcul_ordres(reseau_hydrographique)
    return tab
                      

    
def carte_ordres_Strahler(tab_troncon: pandas, chemin_mnt : str) -> tt.GridObject :
    """Creer une carte avec les ordres de Strahler 
    
    parameters
    tab_troncon : pd.DataFrame
        Extraire données d'ordre de Strahler
    chemin_mnt : str
        Sert de support pour repasser les ordres de Strahler
        
    returns
    carte_ordres_Strahler : tt.Grid0bject
        Une carte colorée par tronçons selon l'ordre de Strahler
        
    """
pass
