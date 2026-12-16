"""Étape 1 : lecture ou préparation des données.

Ce fichier enchaîne les tâches du sous-groupe 1.
Renommez tache1.py, tache2.py, tache3.py selon ce qu'ils font,
et mettez à jour les imports ci-dessous.
"""
import os
from .tache1 import determination_aire_drainee, extraire_reseau, construction_figure
from .tache2 import mnt, decouper
from .tache3 import calcul_longueur_topage, fct_classement_seuil


def etape1_main(vallee: str = "Ossau"):
    """Exécute l'étape 1 et renvoie les données préparées."""
    print("Exécution de l'étape 1 pour la vallée :", vallee)
    nom = vallee.lower().replace("-", "_")

    dossier_dalles = r"H:\TD_info\donnees\donnees_originales\DEM\DEM\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\RGEALTI\1_DONNEES_LIVRAISON_2021-10-00009"
    chemin_contour_bassin = r"H:\TD_info\donnees\donnees_originales\bassins_versants.shp"
    chemin_BD_TOPAGE = r"H:\TD_info\donnees\donnees_originales\SANDRE-EAU-FRANCE\SANDRE-EAU-FRANCE\TronconHydrographique_Topage2023\TronconHydrographique_Topage2023.shp"
    dossier_sortie = r"H:\TD_info\donnees\donnees_calculees"
    chemin_mnt = os.path.join(dossier_sortie, f"mnt_{nom}.tif")
    chemin_decoupe = os.path.join(dossier_sortie, f"mnt_{nom}_decoupe.tif")

    mnt(dossier_dalles, chemin_contour_bassin, vallee, chemin_mnt)
    decouper(chemin_mnt, chemin_contour_bassin, vallee, chemin_decoupe)

    longueur_topage = calcul_longueur_topage(chemin_BD_TOPAGE, chemin_contour_bassin, vallee)
    grille_aire_drainee = determination_aire_drainee(chemin_decoupe)
    tableau_classement_seuil = fct_classement_seuil(grille_aire_drainee, longueur_topage)
    reseau_hydrographique = extraire_reseau(chemin_decoupe, tableau_classement_seuil)
    reseau_hydrographique.to_file(os.path.join(dossier_sortie, f"reseau_hydrographique_{nom}.gpkg"), driver="GPKG")

    figure1 = construction_figure(tableau_classement_seuil, longueur_topage)
    figure1.savefig(os.path.join(dossier_sortie, f"figure1_{nom}.png"), dpi=200)

    return


if __name__ == "__main__":
    etape1_main()

#Pour executer tous les fichiers taches de étape1 :
"""
%cd H:\TD_info\2026-project-relief
%run -m etape1.etape1
"""