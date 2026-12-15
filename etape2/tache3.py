#Freia CHERIT*
#Extraction des données de tronçons de cours d’eau et carte des ordres de Strahler#

import geopandas as gpd 
import pandas as pd 
import numpy as np 
import rasterio as ra
import topotoolbox as ttb

#from tache2 import calcul_ordres
def calcul_ordres(reseau):
    r=reseau.copy()
    r["ordre_strahler"]=1
    return r

def extraire_reseau(chemin_mnt: str, tableau_classement_seuil: np.ndarray):
        tableau = np.asarray(tableau_classement_seuil, dtype=float)
        seuil_m2 = tableau[np.argmin(tableau[:, 0]), 1]
    
        mnt = ttb.read_tif(chemin_mnt)
        ecoulement = ttb.FlowObject(mnt)
        reseau = ttb.StreamObject(ecoulement, units="m2", threshold=seuil_m2)
    
        reseau_hydrographique = reseau.to_geodataframe()
        reseau_hydrographique = reseau_hydrographique.set_crs("EPSG:2154", allow_override=True)
        reseau_hydrographique["id"] = np.arange(len(reseau_hydrographique))
        reseau_hydrographique["longueur_reseau"] = reseau_hydrographique.geometry.length
    
        return (reseau_hydrographique[["id", "longueur_reseau", "geometry"]])


def tab_troncon(reseau_hydrographique, calcul_ordres, chemin_mnt):
    lignes=[]
    with ra.open(chemin_mnt) as mnt:
        for _, troncon in reseau_hydrographique.iterrows():
            geom=troncon.geometry
            amont=geom.coords[0][:2]
            aval=geom.coords[-1][:2]
            alt_amont, alt_aval = [v[0]for v in mnt.sample([amont, aval])]
            longueur=geom.length
            pente=(alt_amont - alt_aval)/longueur if longueur>0 else np.nan
            lignes.append({"id":troncon["id"],"longueur_m":longueur, "pente_m_m":pente})
    tab=pd.DataFrame(lignes)
    ordres=calcul_ordres(reseau_hydrographique)
    tab["ordre_strahler"]=ordres["ordre_strahler"].values
    return tab[["id", "ordre_strahler", "longueur_m", "pente_m_m"]]
                      



if __name__ == "__main__":
    mnts={"Ossau": r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_ossaucuttest.tif",
          "Haute-Soule": r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_saoulecuttest.tif"}
    tableaux=[]
    for nom,chemin in mnts.items():
        reseau=extraire_reseau(chemin, np.array([[0,1000]]))
        tab=tab_troncon(reseau, calcul_ordres, chemin)
        tab["vallée"]=nom
        tableaux.append(tab)
    
    tab_final= pd.concat(tableaux, ignore_index=True)
    print(tab_final.groupby("vallée").size())
    tab_final.to_csv("H:\\TD_info\\donnees\\Relief\\donnees_calculees\\sorties_SG2\\tableau_troncons.csv", 
                     index=False)
    
