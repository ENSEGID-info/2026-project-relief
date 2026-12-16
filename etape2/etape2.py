"""Étape 2 : traitement et analyse des données.

Enchaîne les tâches du sous-groupe 2 :
    tache1 (Martin) : superposition du réseau extrait du MNT et de la BD TOPAGE
    tache2 (Sacha)  : indicateurs par bassin (aire, altitudes, densité de
                      drainage, intégrale hypsométrique) + tableau récapitulatif
    tache3 (Freia)  : ordres de Strahler par tronçon, tableau des tronçons
                      et carte des ordres

Entrées (produites par l'étape 1) :
    mnt_{nom}_decoupe.tif, reseau_hydrographique_{nom}.gpkg
"""
import os

import geopandas as gpd
import matplotlib.pyplot as plt
import rasterio

from .tache1 import superpose_maps
from .tache2 import (
    calculer_aire_bassin,
    calculer_altitudes,
    calculer_longueur_reseau,
    calculer_densite_drainage,
    calculer_integrale_hypsometrique,
    creer_tableau_bassins,
    _altitudes_valides,
)
# calcul_ordres existe dans tache2 ET tache3 : on utilise celle de tache3
# (adaptée aux réseaux issus de TopoToolbox), sous un nom distinct.
from .tache3 import (
    ordres_streamorder,
    calcul_ordres as calcul_ordres_mnt,
    tab_troncon,
    carte_ordres_Strahler,
)


def etape2_main(vallee: str = "Ossau", seuil_m2: float = 100000):
    """Exécute l'étape 2 pour une vallée et renvoie les résultats (dict).

    Parameters
    ----------
    vallee : str
        "Ossau" ou "Haute-Soule".
    seuil_m2 : float
        Seuil d'aire drainée (m2) utilisé à l'étape 1 pour extraire le réseau
        (doit être le même, sinon les ordres de Strahler ne correspondent pas).
    """
    print("Exécution de l'étape 2 pour la vallée :", vallee)
    nom = vallee.lower().replace("-", "_")

    # --- chemins ----------------------------------------------------------
    dossier_calcule = r"H:\TD_info\donnees\donnees_calculees"
    dossier_sortie = os.path.join(dossier_calcule, "sorties_SG2")
    os.makedirs(dossier_sortie, exist_ok=True)

    chemin_bassins = r"H:\TD_info\donnees\donnees_originales\bassins_versants.shp"
    chemin_BD_TOPAGE = (
        r"H:\TD_info\donnees\donnees_originales\SANDRE-EAU-FRANCE\SANDRE-EAU-FRANCE"
        r"\TronconHydrographique_Topage2023\TronconHydrographique_Topage2023.shp"
    )
    chemin_mnt = os.path.join(dossier_calcule, f"mnt_{nom}_decoupe.tif")
    chemin_reseau = os.path.join(dossier_calcule, f"reseau_hydrographique_{nom}.gpkg")

    # --- 1. chargement (tache2) ------------------------------------------
    bassins, mnt, reseau = charger_donnees_vallee(
        chemin_bassins, chemin_mnt, chemin_reseau, vallee
    )

    # --- 2. indicateurs du bassin (tache2) --------------------------------
    aire = calculer_aire_bassin(bassins)
    altitudes = calculer_altitudes(mnt, bassins)
    longueur = calculer_longueur_reseau(reseau)
    densite = calculer_densite_drainage(longueur, aire)
    integrale = calculer_integrale_hypsometrique(_altitudes_valides(mnt, bassins))
    mnt.close()

    # --- 3. ordres de Strahler et tronçons (tache3) -----------------------
    ordres_noeuds = ordres_streamorder(chemin_mnt, seuil_m2)
    troncons = calcul_ordres_mnt(reseau, ordres_noeuds)
    nb_par_ordre = troncons["ordre_strahler"].value_counts().sort_index().to_dict()

    tab_troncons = tab_troncon(reseau, calcul_ordres_mnt, chemin_mnt, seuil_m2)
    tab_troncons["vallée"] = vallee
    tab_troncons.to_csv(
        os.path.join(dossier_sortie, f"tableau_troncons_{nom}.csv"), index=False
    )

    fig = carte_ordres_Strahler(
        troncons, chemin_mnt,
        titre=f"Ordres de Strahler : {vallee}",
        fichier=os.path.join(dossier_sortie, f"carte_strahler_{nom}.png"),
    )

    # --- 4. tableau récapitulatif du bassin (tache2) ----------------------
    tableau_bassin = creer_tableau_bassins([{
        "nom": vallee,
        "aire_km2": aire,
        "altitudes": altitudes,
        "longueur_reseau_km": longueur,
        "densite_drainage_km_km2": densite,
        "integrale_hypsometrique": integrale,
        "ordres_strahler": nb_par_ordre,
    }])
    tableau_bassin.to_csv(
        os.path.join(dossier_sortie, f"tableau_bassin_{nom}.csv"), index=False
    )

    # --- 5. comparaison avec la BD TOPAGE (tache1) ------------------------
    # superpose_maps découpe elle-même la BD TOPAGE autour du réseau extrait
    # (shapefile -> topage_layers=[None]).
    differences = superpose_maps(
        chemin_reseau, chemin_BD_TOPAGE, topage_layers=[None]
    )

    print(tableau_bassin.T)
    return {
        "tableau_bassin": tableau_bassin,
        "tableau_troncons": tab_troncons,
        "troncons": troncons,
        "differences": differences,
        "figure_strahler": fig,
    }


def charger_donnees_vallee(chemin_bassins, chemin_mnt, chemin_reseau, vallee):
    """Comme tache2.charger_donnees, mais ne garde que la vallée demandée."""
    bassins = gpd.read_file(chemin_bassins).to_crs("EPSG:2154")
    bassins = bassins[bassins["vallee"] == vallee]
    mnt = rasterio.open(chemin_mnt)
    reseau = gpd.read_file(chemin_reseau).to_crs("EPSG:2154")
    return bassins, mnt, reseau


if __name__ == "__main__":
    resultats = [etape2_main(v) for v in ("Ossau", "Haute-Soule")]
    plt.show()

#Pour exécuter l'étape 2 :
"""
%cd H:\TD_info\2026-project-relief
%run -m etape2.etape2
"""