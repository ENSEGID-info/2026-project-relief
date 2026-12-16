
from collections import defaultdict
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.mask

from shapely.geometry import MultiLineString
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

def calcul_ordres(
    reseau_hydrographique: gpd.GeoDataFrame
) -> gpd.GeoDataFrame:

    reseau = reseau_hydrographique.copy().reset_index(drop=True)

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
# 13. PROGRAMME PRINCIPAL
# ======================================================================

# Chemin du fichier des bassins versants

chemin_bassins = (
    r"H:\TD_info\donnees\Relief\donnees_originales"
    r"\bassins_versants\Donnees_Projets_Info_1A"
    r"\bassins_versants.shp"
)


# Fichiers des deux vallées
# Les chemins de la Haute-Soule reprennent ceux de ton code initial.
# Les chemins d'Ossau sont à vérifier sur ton ordinateur.

vallees = [

    (
        "Haute_Soule",
        "Saison_Mauleon",
        r"H:\TD_info\donnees\Relief\donnees_calculees\mnt_saoulecuttest.tif",
        r"H:\TD_info\donnees\Relief\donnees_calculees\reseau_hydrographique_haute_soule.gpkg"
    ),

    (
        "Ossau",
        "Ossau_Oloron",
        r"H:\TD_info\donnees\Relief\donnees_calculees\mnt_ossaucuttest.tif",
        r"H:\TD_info\donnees\Relief\donnees_calculees\reseau_hydrographique_ossau.gpkg"
    )

]


# ======================================================================
# 14. VERIFICATION DE L'EXISTENCE DES FICHIERS
# ======================================================================

fichiers_a_verifier = [chemin_bassins]

for nom, nom_bassin, chemin_mnt, chemin_reseau in vallees:

    fichiers_a_verifier.append(chemin_mnt)
    fichiers_a_verifier.append(chemin_reseau)

for chemin in fichiers_a_verifier:

    if not os.path.isfile(chemin):

        raise FileNotFoundError(
            f"\nFichier introuvable : {chemin}\n"
            "Vérifie le nom et l'emplacement du fichier."
        )

print("Tous les fichiers ont été trouvés !")


# ======================================================================
# 15. CALCUL DES INDICATEURS DES DEUX VALLEES
# ======================================================================

indicateurs = []

for nom_vallee, nom_bassin, chemin_mnt, chemin_reseau in vallees:

    print(f"\nCalcul des indicateurs pour {nom_vallee}...")

    bassins, mnt, reseau = charger_donnees(
        chemin_bassins,
        chemin_mnt,
        chemin_reseau
    )

    try:

        # Sélection du bassin versant

        bassin = bassins[bassins["nom"] == nom_bassin]

        if bassin.empty:

            raise ValueError(
                f"Le bassin {nom_bassin} est introuvable "
                "dans le fichier des bassins versants."
            )

        # Calcul de tous les indicateurs

        resultat = indicateurs_vallee(
            nom_vallee,
            bassin,
            mnt,
            reseau
        )

        indicateurs.append(resultat)

        print(f"Calcul terminé pour {nom_vallee}.")

    finally:

        mnt.close()


# ======================================================================
# 16. CREATION DU TABLEAU COMPARATIF
# ======================================================================

tableau = creer_tableau_bassins(indicateurs)

# Remplacer les valeurs manquantes par 0 pour les nombres de tronçons
colonnes_strahler = [
    col for col in tableau.columns
    if col.startswith("nb_troncons_ordre_")
]

tableau[colonnes_strahler] = (
    tableau[colonnes_strahler].fillna(0).astype(int)
)

# Affichage de toutes les colonnes

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

print("\n==========================================")
print("TABLEAU COMPARATIF HAUTE-SOULE / OSSAU")
print("==========================================\n")

print(tableau)


# ======================================================================
# 17. EXPORT AU FORMAT CSV
# ======================================================================

tableau.to_csv(
    r"H:\\TD_info\\donnees\\Relief\\donnees_calculees\\tableau_comparatif_vallees.csv",
    index=False,
    sep=";",
    encoding="utf-8-sig"
)

print("\n==========================================")
print("EXPORTATION TERMINEE")
print("==========================================")

print("Fichier créé : tableau_comparatif_vallees.csv")
print("Nombre de vallées :", len(tableau))
print("Nombre de caractéristiques :", len(tableau.columns))
