"""Étape 1 : lecture ou préparation des données.

Ce fichier enchaîne les tâches du sous-groupe 1.
Renommez tache1.py, tache2.py, tache3.py selon ce qu'ils font,
et mettez à jour les imports ci-dessous.
"""
import os
from .tache1 import determination_aire_drainee, extraire_reseau, construction_figure
from .tache2 import mnt, decouper
from .tache3 import calcul_longueur_topage, fct_classement_seuil


def etape1_main():
    """Exécute l'étape 1 et renvoie les données préparées."""
    print("Exécution de l'étape 1...")
    dossier_dalles = "H:\\TD_info\donnees\\donnees_originales\\DEM\\DEM\\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\\RGEALTI\\1_DONNEES_LIVRAISON_2021-10-00009"
    chemin_bassin = "H:\\TD_info\\donnees\\donnees_originales\\bassins_versants.shp"
    chemin_mnt = "H:\\TD_info\\donnees\\donnees_calculees\\sorties_SG1\\mnt_test1.tif"
    mnt(dossier_dalles, chemin_bassin, chemin_mnt)
    

    return

etape1_main()



#Pour executer tous les fichiers taches de étape1 :
"""
%cd H:\TD_info\2026-project-relief
%run -m etape1.etape1
"""