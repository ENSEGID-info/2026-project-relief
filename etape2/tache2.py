from collections import defaultdict
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.mask

from shapely.geometry import LineString, MultiLineString
from shapely.ops import linemerge


CRS_L93 = "EPSG:2154"


# ======================================================================
# 1. EXTRACTION DU RESEAU HYDROGRAPHIQUE
# ======================================================================

def extraire_reseau(chemin_mnt: str, tableau_classement_seuil: np.ndarray):

    tableau = np.asarray(tableau_classement_seuil, dtype=float)
    seuil_m2 = tableau[np.argmin(tableau[:, 0]), 1]

    import topotoolbox as ttb

    mnt = ttb.read_tif(chemin_mnt)
    ecoulement = ttb.FlowObject(mnt)
    reseau = ttb.StreamObject(ecoulement, units="m2", threshold=seuil_m2)

    reseau_hydrographique = reseau.to_geodataframe()
    reseau_hydrographique = reseau_hydrographique.set_crs(
        CRS_L93, allow_override=True
    )

    reseau_hydrographique["id"] = np.arange(len(reseau_hydrographique))
    reseau_hydrographique["longueur_reseau"] = (
        reseau_hydrographique.geometry.length
    )

    return reseau_hydrographique[
        ["id", "longueur_reseau", "geometry"]
    ]


# ======================================================================
# 2. CHARGEMENT DES DONNEES
# ======================================================================

def charger_donnees(
    chemin_bassins: str,
    chemin_mnt: str,
    chemin_reseau: str
):

    """Charge les bassins versants, le MNT et le réseau hydrographique."""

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


# ======================================================================
# 3. CALCUL DE L'AIRE DU BASSIN
# ======================================================================

def calculer_aire_bassin(bassin: gpd.GeoDataFrame) -> float:

    if bassin.crs is not None and bassin.crs.to_epsg() != 2154:
        bassin = bassin.to_crs(CRS_L93)

    return float(bassin.geometry.area.sum() / 1e6)


# ======================================================================
# 4. EXTRACTION DES ALTITUDES
# ======================================================================

def _altitudes_valides(
    mnt: rasterio.io.DatasetReader,
    bassin: gpd.GeoDataFrame
) -> np.ndarray:

    if bassin.crs is not None and mnt.crs is not None and bassin.crs != mnt.crs:
        bassin = bassin.to_crs(mnt.crs)

    image, _ = rasterio.mask.mask(
        mnt,
        bassin.geometry,
        crop=True,
        filled=False
    )

    alt = image[0].compressed().astype(float)

    return alt[np.isfinite(alt)]


# ======================================================================
# 5. CALCUL DES ALTITUDES
# ======================================================================

def calculer_altitudes(
    mnt: rasterio.io.DatasetReader,
    bassin: gpd.GeoDataFrame
) -> dict:

    alt = _altitudes_valides(mnt, bassin)

    if alt.size == 0:
        raise ValueError("Aucun pixel de MNT valide dans le bassin.")

    return {
        "alt_min_m": float(alt.min()),
        "alt_max_m": float(alt.max()),
        "alt_moy_m": float(alt.mean())
    }


# ======================================================================
# 6. CALCUL DE LA LONGUEUR DU RESEAU
# ======================================================================

def calculer_longueur_reseau(
    reseau_hydrographique: gpd.GeoDataFrame
) -> float:

    return float(
        reseau_hydrographique.geometry.length.sum() / 1000.0
    )


# ======================================================================
# 7. CALCUL DE LA DENSITE DE DRAINAGE
# ======================================================================

def calculer_densite_drainage(
    longueur_reseau_km: float,
    aire_bassin_km2: float
) -> float:

    if aire_bassin_km2 <= 0:
        raise ValueError("L'aire du bassin doit être strictement positive.")

    return float(longueur_reseau_km / aire_bassin_km2)


# ======================================================================
# 8. EXTREMITES DES TRONCONS
# ======================================================================

def _extremites(geom) -> tuple[tuple, tuple]:

    if isinstance(geom, MultiLineString):

        geom = linemerge(geom)

        if isinstance(geom, MultiLineString):

            parties = list(geom.geoms)
            debut = parties[0].coords[0]
            fin = parties[-1].coords[-1]

        else:
            debut = geom.coords[0]
            fin = geom.coords[-1]

    else:
        debut = geom.coords[0]
        fin = geom.coords[-1]

    arrondi = lambda p: (round(p[0], 3), round(p[1], 3))

    return arrondi(debut), arrondi(fin)


# ======================================================================
# 9. CALCUL DES ORDRES DE STRAHLER
# ======================================================================

def _decouper_aux_confluences(reseau):
    """Coupe les lignes là où un affluent les rejoint au milieu."""
    lignes = reseau.explode(index_parts=False).reset_index(drop=True)
    bouts = {p for g in lignes.geometry for p in (g.coords[0], g.coords[-1])}
    morceaux = []
    for g in lignes.geometry:
        pts = list(g.coords)
        debut = 0
        for k in range(1, len(pts)):
            if pts[k] in bouts or k == len(pts) - 1:
                morceaux.append(LineString(pts[debut:k + 1]))
                debut = k
    return gpd.GeoDataFrame(geometry=morceaux, crs=reseau.crs)


def calcul_ordres(
    reseau_hydrographique: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:

    reseau = reseau_hydrographique.copy().reset_index(drop=True)

    reseau = _decouper_aux_confluences(reseau)
    extremites = [_extremites(g) for g in reseau.geometry]

    finissent_en = defaultdict(list)

    for i, (_, fin) in enumerate(extremites):
        finissent_en[fin].append(i)

    amont = {
        i: [j for j in finissent_en.get(deb, []) if j != i]
        for i, (deb, _) in enumerate(extremites)
    }

    restants = {
        i: len(a) for i, a in amont.items()
    }

    aval_de = defaultdict(list)

    for i, a in amont.items():
        for j in a:
            aval_de[j].append(i)

    ordre = {}

    file = [
        i for i, n in restants.items()
        if n == 0
    ]

    while file:

        i = file.pop()

        if not amont[i]:
            ordre[i] = 1

        else:

            ordres_amont = [
                ordre[j] for j in amont[i]
            ]

            o_max = max(ordres_amont)

            ordre[i] = (
                o_max + 1
                if ordres_amont.count(o_max) >= 2
                else o_max
            )

        for k in aval_de[i]:

            restants[k] -= 1

            if restants[k] == 0:
                file.append(k)

    reseau["ordre_strahler"] = [
        int(ordre.get(i, 1))
        for i in range(len(reseau))
    ]

    return reseau


# ======================================================================
# 10. CALCUL DE L'INTEGRALE HYPSOMETRIQUE
# ======================================================================

def calculer_integrale_hypsometrique(
    altitudes_m: np.ndarray
) -> float:

    alt = np.asarray(altitudes_m, dtype=float)
    alt = alt[np.isfinite(alt)]

    if alt.size == 0:
        raise ValueError("Tableau d'altitudes vide.")

    a_min = alt.min()
    a_max = alt.max()

    if a_max == a_min:
        raise ValueError("Altitudes toutes identiques : intégrale non définie.")

    return float(
        (alt.mean() - a_min) / (a_max - a_min)
    )


# ======================================================================
# 11. CREATION DU TABLEAU RECAPITULATIF
# ======================================================================

def creer_tableau_bassins(
    indicateurs_bassins: list[dict]
) -> pd.DataFrame:

    lignes = []

    for indic in indicateurs_bassins:

        ligne = {}

        for cle, valeur in indic.items():

            if isinstance(valeur, dict) and "strahler" in cle.lower():

                for ordre, nb in sorted(valeur.items()):
                    ligne[f"nb_troncons_ordre_{ordre}"] = nb

            elif isinstance(valeur, dict):

                ligne.update(valeur)

            else:

                ligne[cle] = valeur

        lignes.append(ligne)

    return pd.DataFrame(lignes)


# ======================================================================
# 12. CALCUL DE TOUS LES INDICATEURS D'UNE VALLEE
# ======================================================================

def indicateurs_vallee(nom, bassin, mnt, reseau):

    aire = calculer_aire_bassin(bassin)

    longueur = calculer_longueur_reseau(reseau)

    alt_valides = _altitudes_valides(mnt, bassin)

    ordres = calcul_ordres(reseau)

    return {

        "nom": nom,

        "aire_km2": aire,

        "altitudes": calculer_altitudes(mnt, bassin),

        "longueur_reseau_km": longueur,

        "densite_drainage_km_km2": calculer_densite_drainage(
            longueur,
            aire
        ),

        "nb_troncons_strahler": (
            ordres["ordre_strahler"].value_counts().to_dict()
        ),

        "integrale_hypsometrique": (
            calculer_integrale_hypsometrique(alt_valides)
        )

    }


# ======================================================================
# 13. PROGRAMME PRINCIPAL (uniquement si on lance ce fichier directement)
# ======================================================================

def selectionner_bassin(bassins, vallee, nom_bassin):
    """Sélectionne le bassin : colonne 'vallee' (étape 1) ou, à défaut, 'nom'."""
    if "vallee" in bassins.columns:
        bassin = bassins[bassins["vallee"] == vallee]
        if not bassin.empty:
            return bassin
    if "nom" in bassins.columns:
        bassin = bassins[bassins["nom"] == nom_bassin]
        if not bassin.empty:
            return bassin
    raise ValueError(
        f"Bassin introuvable (vallee={vallee!r}, nom={nom_bassin!r}). "
        f"Colonnes disponibles : {list(bassins.columns)}"
    )


def main():
    # Mêmes chemins que l'étape 1
    chemin_bassins = r"H:\TD_info\donnees\donnees_originales\bassins_versants.shp"
    dossier_calcule = r"H:\TD_info\donnees\donnees_calculees"

    # (nom de la vallée, nom du bassin dans la colonne 'nom')
    vallees = [("Haute-Soule", "Saison_Mauleon"), ("Ossau", "Ossau_Oloron")]

    indicateurs = []
    for vallee, nom_bassin in vallees:
        nom = vallee.lower().replace("-", "_")
        chemin_mnt = os.path.join(dossier_calcule, f"mnt_{nom}_decoupe.tif")
        chemin_reseau = os.path.join(dossier_calcule, f"reseau_hydrographique_{nom}.gpkg")

        for chemin in (chemin_bassins, chemin_mnt, chemin_reseau):
            if not os.path.isfile(chemin):
                raise FileNotFoundError(f"Fichier introuvable : {chemin}")

        print(f"\nCalcul des indicateurs pour {vallee}...")
        bassins, mnt, reseau = charger_donnees(chemin_bassins, chemin_mnt, chemin_reseau)
        try:
            bassin = selectionner_bassin(bassins, vallee, nom_bassin)
            indicateurs.append(indicateurs_vallee(vallee, bassin, mnt, reseau))
        finally:
            mnt.close()

    tableau = creer_tableau_bassins(indicateurs)
    colonnes_strahler = [c for c in tableau.columns if c.startswith("nb_troncons_ordre_")]
    tableau[colonnes_strahler] = tableau[colonnes_strahler].fillna(0).astype(int)

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    print(tableau)

    chemin_csv = os.path.join(dossier_calcule, "tableau_comparatif_vallees.csv")
    tableau.to_csv(chemin_csv, index=False, sep=";", encoding="utf-8-sig")
    print("Fichier créé :", chemin_csv)
    return tableau


if __name__ == "__main__":
    main()