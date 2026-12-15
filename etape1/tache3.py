# -*- coding: utf-8 -*-
"""
Éditeur de Spyder

Ceci est un script temporaire.
"""

import geopandas as gpd
import numpy as np
import rasterio
import os

chemin_BD_TOPAGE = "H:/TD_info/donnees/SANDRE-EAU-FRANCE/SANDRE-EAU-FRANCE/TronconHydrographique_Topage2023/TronconHydrographique_Topage2023.shp"
chemin_contour_bassin = "H:/TD_info/donnees/bassins_versants.shp"

def calcul_longueur_topage(chemin_BD_TOPAGE: str, chemin_contour_bassin: str) -> float:
    """Calculer longueur de référence du réseau hydrographique

    Parameters
    ----------
    chemin_BD_TOPAGE : str
        chemin d'accès du fichier BD TOPAGE correspondant
    contour_bassin : gpd.GeoDataFrame
        contour du bassin

    Returns
    -------
    longueur_topage : float
        Longueur totale du réseau de référence BD TOPAGE sur le bassin (en m)
    """
    contour_bassin=gpd.read_file(chemin_contour_bassin)
    contour_epsg4326 = contour_bassin.to_crs(epsg=4326)
    print("je suis là1")
    # Lecture du réseau BD TOPAGE (lignes des cours d'eau)
    topage = gpd.read_file(chemin_BD_TOPAGE,mask=contour_epsg4326.union_all())
    print (topage)
    
    print("je suis là1")
    # Tout passer en Lambert 93 pour que les longueurs soient en mètres
    if topage.crs is None:
        raise ValueError("La BD TOPAGE n'a pas de système de coordonnées défini.")
    topage = topage.to_crs(epsg=2154)
    contour = contour_bassin.to_crs(epsg=2154)
    print("je suis là1")

    # Ne garder que les tronçons situés dans le bassin (découpés au contour)
    topage_bassin = gpd.clip(topage, contour)
    topage_bassin = topage_bassin[~topage_bassin.geometry.is_empty]
    print(topage_bassin)
    print("je suis là1")

    # Somme des longueurs (m)
    longueur_topage = float(topage_bassin.geometry.length.sum())
    print("je suis là2")
    print (longueur_topage)
    return longueur_topage

 
def fct_classement_seuil(grille_aire_drainee: str, longueur_topage: float) -> np.ndarray:
    """Calculer les longueurs totales des réseaux hydrographiques pour chaque seuil
    et comparaison avec longueur_topage afin d'effectuer un classement de
    ressemblance avec longueur_topage

    Parameters
    ----------
    grille_aire_drainee : str
        chemin d'accès du fichier "grille aire drainée" (GeoTIFF, Lambert 93)
    longueur_topage : float
        Longueur totale du réseau de référence BD TOPAGE sur le bassin (en m)
    seuils : np.ndarray, optionnel
        Seuils d'aire drainée à tester (en m2). Par défaut : 50 valeurs
        réparties en échelle logarithmique entre 10 pixels et la moitié de
        l'aire drainée maximale.

    Returns
    -------
    tableau_classement_seuil : np.ndarray
        Tableau des différents seuils (en m2) classés (colonnes classement,
        seuil et longueur totale réseau)
    """
    # Lecture de la grille d'aire drainée
    with rasterio.open(grille_aire_drainee) as src:
        aire = src.read(1).astype(float)
        nodata = src.nodata
        taille_pixel = abs(src.res[0])  # m (Lambert 93)

    # Masquer les valeurs sans donnée
    valide = np.isfinite(aire)
    if nodata is not None:
        valide &= aire != nodata
    aire = np.where(valide, aire, np.nan)

    # Seuils par défaut (m2)
    if seuils is None:
        aire_max = np.nanmax(aire)
        seuils = np.logspace(np.log10(10 * taille_pixel ** 2),
                             np.log10(aire_max / 2), 50)
    seuils = np.asarray(seuils, dtype=float)
    print("je suis la3")
    # Longueur du réseau pour chaque seuil : nombre de pixels "rivière"
    # (aire drainée >= seuil) multiplié par la taille du pixel
    longueurs = np.array([np.count_nonzero(aire >= s) * taille_pixel
                          for s in seuils])

    # Classement : écart absolu à la longueur de référence BD TOPAGE
    ecarts = np.abs(longueurs - longueur_topage)
    ordre = np.argsort(ecarts, kind="stable")  # le plus ressemblant en premier
    classement = np.arange(1, len(seuils) + 1)

    # Colonnes : classement, seuil (m2), longueur totale du réseau (m)
    tableau_classement_seuil = np.column_stack((classement, seuils[ordre], longueurs[ordre]))
    return tableau_classement_seuil

chemin_BD_TOPAGE = "H:/TD_info/donnees/SANDRE-EAU-FRANCE/SANDRE-EAU-FRANCE/TronconHydrographique_Topage2023/TronconHydrographique_Topage2023.shp"
chemin_contour_bassin = "H:/TD_info/donnees/bassins_versants.shp"
longueur_topage = calcul_longueur_topage(chemin_BD_TOPAGE, chemin_contour_bassin)

dossier_sortie = r"H:\TD_info\donnees\donnees_calculees"
nom_mnt = os.path.splitext(os.path.basename(chemin_mnt))[0]
chemin_grille_aire_drainee = os.path.join(dossier_sortie, nom_mnt + "_aire_drainee.tif")
determination_aire_drainee(chemin_mnt)
extraire_reseau(chemin_mnt, tableau_classement_seuil)

chemin_grille_aire_drainee = base + "_aire_drainee.tif"
grille_aire_drainee = ""
seuils = np.array([2, 5, 7])
tableau_classement_seuil = fct_classement_seuil(grille_aire_drainee, longueur_topage, seuils)
