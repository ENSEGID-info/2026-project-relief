# Sacha
from collections import defaultdict

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.io
import rasterio.mask
from shapely.geometry import MultiLineString
from shapely.ops import linemerge

CRS_L93 = "EPSG:2154"


# ----------------------------------------------------------------------
# Récupération des données
# ----------------------------------------------------------------------
def charger_donnees(
    chemin_bassins: str, chemin_mnt: str, chemin_reseau: str
) -> tuple[gpd.GeoDataFrame, rasterio.io.DatasetReader, gpd.GeoDataFrame]:
    """Charge les bassins versants, le MNT et le réseau hydrographique.

    Parameters
    ----------
    chemin_bassins : str
        Chemin du fichier des bassins versants (Shapefile).
    chemin_mnt : str
        Chemin du MNT (GeoTIFF, altitudes en mètres).
    chemin_reseau : str
        Chemin du fichier du réseau hydrographique (Shapefile).

    Returns
    -------
    bassins : gpd.GeoDataFrame
        Bassins versants, reprojetés en Lambert 93 si nécessaire.
    mnt : rasterio.io.DatasetReader
        MNT ouvert en lecture (à fermer avec mnt.close()).
    reseau : gpd.GeoDataFrame
        Réseau hydrographique, reprojeté en Lambert 93 si nécessaire.
    """
    bassins = gpd.read_file(chemin_bassins)
    if bassins.crs is None:
        bassins = bassins.set_crs(CRS_L93)
    elif bassins.crs.to_epsg() != 2154:
        bassins = bassins.to_crs(CRS_L93)

    mnt = rasterio.open(chemin_mnt)

    reseau = gpd.read_file(chemin_reseau)
    if reseau.crs is None:
        reseau = reseau.set_crs(CRS_L93)
    elif reseau.crs.to_epsg() != 2154:
        reseau = reseau.to_crs(CRS_L93)

    return bassins, mnt, reseau


# ----------------------------------------------------------------------
# Calculs
# ----------------------------------------------------------------------
def calculer_aire_bassin(bassin: gpd.GeoDataFrame) -> float:
    """Calcule l'aire du bassin versant en km2.

    Parameters
    ----------
    bassin : gpd.GeoDataFrame
        Polygone(s) du bassin versant, dans un système de coordonnées
        projeté en mètres (Lambert 93).

    Returns
    -------
    aire_bassin : float
        Aire du bassin versant (km2).
    """
    if bassin.crs is not None and bassin.crs.to_epsg() != 2154:
        bassin = bassin.to_crs(CRS_L93)
    return float(bassin.geometry.area.sum() / 1e6)


def _altitudes_valides(
    mnt: rasterio.io.DatasetReader, bassin: gpd.GeoDataFrame
) -> np.ndarray:
    """Renvoie les altitudes valides (m) du MNT situées dans le bassin (tableau 1D)."""
    if bassin.crs is not None and mnt.crs is not None and bassin.crs != mnt.crs:
        bassin = bassin.to_crs(mnt.crs)
    image, _ = rasterio.mask.mask(
        mnt, bassin.geometry, crop=True, nodata=mnt.nodata, filled=True
    )
    alt = image[0].astype(float)
    valide = np.isfinite(alt)
    if mnt.nodata is not None:
        valide &= alt != mnt.nodata
    return alt[valide]


def calculer_altitudes(
    mnt: rasterio.io.DatasetReader, bassin: gpd.GeoDataFrame
) -> dict:
    """Extrait les altitudes du MNT dans le bassin et calcule
    les altitudes minimale, maximale et moyenne.

    Parameters
    ----------
    mnt : rasterio.io.DatasetReader
        Modèle numérique de terrain, altitudes en mètres.
    bassin : gpd.GeoDataFrame
        Polygone du bassin versant.

    Returns
    -------
    altitudes : dict
        Dictionnaire {"alt_min_m", "alt_max_m", "alt_moy_m"} (m).
    """
    alt = _altitudes_valides(mnt, bassin)
    if alt.size == 0:
        raise ValueError("Aucun pixel de MNT valide dans le bassin.")
    return {
        "alt_min_m": float(alt.min()),
        "alt_max_m": float(alt.max()),
        "alt_moy_m": float(alt.mean()),
    }


def calculer_longueur_reseau(reseau_hydrographique: gpd.GeoDataFrame) -> float:
    """Mesure la longueur totale du réseau en additionnant la longueur
    de tous les tronçons.

    Parameters
    ----------
    reseau_hydrographique : gpd.GeoDataFrame
        Lignes du réseau des cours d'eau du bassin versant
        (Lambert 93, donc longueurs en mètres).

    Returns
    -------
    longueur_reseau_km : float
        Longueur totale du réseau (km).
    """
    return float(reseau_hydrographique.geometry.length.sum() / 1000.0)


def calculer_densite_drainage(longueur_reseau_km: float, aire_bassin_km2: float) -> float:
    """Calcule la densité de drainage du bassin versant.

    Parameters
    ----------
    longueur_reseau_km : float
        Longueur totale du réseau hydrographique (km).
    aire_bassin_km2 : float
        Aire du bassin versant (km2).

    Returns
    -------
    densite_drainage : float
        Densité de drainage (km/km2).
    """
    if aire_bassin_km2 <= 0:
        raise ValueError("L'aire du bassin doit être strictement positive.")
    return float(longueur_reseau_km / aire_bassin_km2)


def _extremites(geom) -> tuple[tuple, tuple]:
    """Renvoie (début, fin) d'une ligne, arrondis pour comparer les nœuds."""
    if isinstance(geom, MultiLineString):
        geom = linemerge(geom)
        if isinstance(geom, MultiLineString):  # non fusionnable : première et dernière parties
            parties = list(geom.geoms)
            debut, fin = parties[0].coords[0], parties[-1].coords[-1]
        else:
            debut, fin = geom.coords[0], geom.coords[-1]
    else:
        debut, fin = geom.coords[0], geom.coords[-1]
    arrondi = lambda p: (round(p[0], 3), round(p[1], 3))
    return arrondi(debut), arrondi(fin)


def calcul_ordres(reseau_hydrographique: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Parcourt le réseau et calcule l'ordre de Strahler de chaque tronçon.

    Les lignes sont supposées orientées de l'amont vers l'aval (début de
    ligne = amont), ce qui est le cas d'un réseau extrait d'un MNT.

    Parameters
    ----------
    reseau_hydrographique : gpd.GeoDataFrame
        Tronçons du réseau (Lambert 93), orientés vers l'aval.

    Returns
    -------
    ordres_strahler : gpd.GeoDataFrame
        Copie du réseau avec une colonne supplémentaire
        ordre_strahler (int, 1 = source).
    """
    reseau = reseau_hydrographique.copy().reset_index(drop=True)
    extremites = [_extremites(g) for g in reseau.geometry]

    # tronçons dont la fin est un nœud donné (= affluents amont d'un tronçon qui y commence)
    finissent_en = defaultdict(list)
    for i, (_, fin) in enumerate(extremites):
        finissent_en[fin].append(i)
    amont = {i: [j for j in finissent_en.get(deb, []) if j != i]
             for i, (deb, _) in enumerate(extremites)}

    # nombre d'amonts restant à traiter (tri topologique de Kahn)
    restants = {i: len(a) for i, a in amont.items()}
    aval_de = defaultdict(list)
    for i, a in amont.items():
        for j in a:
            aval_de[j].append(i)

    ordre = {}
    file = [i for i, n in restants.items() if n == 0]
    while file:
        i = file.pop()
        if not amont[i]:
            ordre[i] = 1
        else:
            ordres_amont = [ordre[j] for j in amont[i]]
            o_max = max(ordres_amont)
            ordre[i] = o_max + 1 if ordres_amont.count(o_max) >= 2 else o_max
        for k in aval_de[i]:
            restants[k] -= 1
            if restants[k] == 0:
                file.append(k)

    # tronçons non résolus (boucle ou orientation incohérente) : ordre 1 par défaut
    reseau["ordre_strahler"] = [int(ordre.get(i, 1)) for i in range(len(reseau))]
    return reseau


def calculer_integrale_hypsometrique(altitudes_m: np.ndarray) -> float:
    """Calcule l'intégrale hypsométrique du bassin versant.

    Parameters
    ----------
    altitudes_m : np.ndarray
        Tableau des altitudes valides du bassin (m).

    Returns
    -------
    integrale_hypsometrique : float
        Intégrale hypsométrique (sans unité) :
        (altitude moyenne - altitude minimale) / (altitude maximale - altitude minimale).
    """
    alt = np.asarray(altitudes_m, dtype=float)
    alt = alt[np.isfinite(alt)]
    if alt.size == 0:
        raise ValueError("Tableau d'altitudes vide.")
    a_min, a_max = alt.min(), alt.max()
    if a_max == a_min:
        raise ValueError("Altitudes toutes identiques : intégrale non définie.")
    return float((alt.mean() - a_min) / (a_max - a_min))


# ----------------------------------------------------------------------
# Mise en tableau
# ----------------------------------------------------------------------
def creer_tableau_bassins(indicateurs_bassins: list[dict]) -> pd.DataFrame:
    """Regroupe les indicateurs calculés pour chaque bassin
    dans un tableau récapitulatif.

    Parameters
    ----------
    indicateurs_bassins : list[dict]
        Un dictionnaire par bassin : nom, aire (km2), altitudes (m),
        longueur du réseau (km), densité de drainage (km/km2),
        intégrale hypsométrique et nombre de tronçons par ordre de
        Strahler (valeur de type dict {ordre: nombre}, développée en
        colonnes nb_troncons_ordre_1, nb_troncons_ordre_2, ...).

    Returns
    -------
    tableau_bassins : pd.DataFrame
        Tableau récapitulatif, une ligne par bassin.
    """
    lignes = []
    for indic in indicateurs_bassins:
        ligne = {}
        for cle, valeur in indic.items():
            if isinstance(valeur, dict) and "strahler" in cle.lower():
                for ordre, nb in sorted(valeur.items()):
                    ligne[f"nb_troncons_ordre_{ordre}"] = nb
            elif isinstance(valeur, dict):
                ligne.update(valeur)  # ex. {"alt_min_m": ..., "alt_max_m": ...}
            else:
                ligne[cle] = valeur
        lignes.append(ligne)
    return pd.DataFrame(lignes)

reseau_hydrographique=gpd.read_file("C:\\Users\\sberlier\\Downloads\\Relief\\Relief\\donnees_fausses\\sorties_SG1\\reseau_haute_soule.shp")
reseau=calcul_ordres(reseau_hydrographique)