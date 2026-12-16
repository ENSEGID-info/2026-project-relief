r"""Étape 3 : comparaison des vallées d'Ossau et de Haute-Soule.

Ce fichier enchaîne les tâches du sous-groupe 3 :
tableau comparatif, courbes hypsométriques, profils en long
et relations pente-aire drainée.

Avant de le lancer, il faut pour les deux vallées :
- le MNT découpé et le réseau hydrographique (étape 1),
- la grille d'aire drainée (étape 1, determination_aire_drainee),
- le CSV des indicateurs (sous-groupe 2).

Pour exécuter tous les fichiers tâches de l'étape 3 :
    %cd H:\TD_info\2026-project-relief
    %run -m etape3.etape3
"""
import os

import geopandas as gpd
import matplotlib.pyplot as plt

from .tache1 import tableau_comparatif, altitudes_et_surfaces, tracer_courbes_vallees
from .tache2 import produire_figures


def etape3_main():
    """Exécute l'étape 3 pour les deux vallées et enregistre les résultats."""
    print("Exécution de l'étape 3 : comparaison Ossau / Haute-Soule")

    # Chemins à vérifier
    dossier_entree = r"H:\TD_info\donnees\donnees_calculees"
    dossier_sortie = r"H:\TD_info\donnees\donnees_calculees"

    reseaux, chemins_mnt, chemins_aire, chemins_csv = {}, {}, {}, {}
    for vallee in ["Ossau", "Haute-Soule"]:
        nom = vallee.lower().replace("-", "_")
        chemins_mnt[vallee] = os.path.join(dossier_entree, f"mnt_{nom}_decoupe.tif")
        # determination_aire_drainee nomme la grille : <nom du MNT>_aire_drainee.tif
        chemins_aire[vallee] = os.path.join(dossier_entree, f"mnt_{nom}_decoupe_aire_drainee.tif")
        chemins_csv[vallee] = os.path.join(dossier_entree, "sorties_SG2", f"tableau_bassin_{nom}.csv")
        chemin_reseau = os.path.join(dossier_entree, f"reseau_hydrographique_{nom}.gpkg")

        # Vérifie que tous les fichiers d'entrée existent avant de calculer
        for chemin in [chemins_mnt[vallee], chemins_aire[vallee], chemins_csv[vallee], chemin_reseau]:
            if not os.path.exists(chemin):
                raise FileNotFoundError(f"Fichier manquant : {chemin}")

        reseaux[vallee] = gpd.read_file(chemin_reseau)

    # 9. Tableau comparatif
    tableau = tableau_comparatif(chemins_csv["Ossau"], chemins_csv["Haute-Soule"])
    tableau.to_csv(os.path.join(dossier_sortie, "comparaison_vallees.csv"), sep=";", encoding="utf-8-sig")
    print(tableau)

    # 10 et 11. Profils en long et relations pente-aire
    produire_figures(reseaux, chemins_mnt, chemins_aire, dossier_sortie)

    # 12. Courbes hypsométriques
    ossau = altitudes_et_surfaces(chemins_mnt["Ossau"])
    haute_soule = altitudes_et_surfaces(chemins_mnt["Haute-Soule"])
    tracer_courbes_vallees(ossau, haute_soule, os.path.join(dossier_sortie, "courbes_hypsometriques.png"))

    plt.show()


if __name__ == "__main__":
    etape3_main()