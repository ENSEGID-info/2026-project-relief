import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import rasterio

# ---------------------------------------------------------------------------
# 10. Profils en long des cours d'eau principaux
# ---------------------------------------------------------------------------

def extraire_profil_principal(reseau_hydrographique: gpd.GeoDataFrame, chemin_mnt: str) -> pd.DataFrame:
    """Extrait le profil en long du cours d'eau principal d'un bassin.

    Le cours d'eau principal est le chemin le plus long depuis l'exutoire
    en remontant le réseau. L'exutoire est l'extrémité du réseau dont
    l'altitude est la plus basse. Le sens de numérisation des lignes
    n'a pas d'importance.

    Parameters
    ----------
    reseau_hydrographique : gpd.GeoDataFrame
        Lignes du réseau du bassin (Lambert 93), colonnes id et longueur_reseau,
        fournies par le sous-groupe 1 (extraire_reseau). Les lignes doivent se rejoindre
        exactement aux confluences (mêmes coordonnées d'extrémité).
    chemin_mnt : str
        Chemin du MNT du bassin (GeoTIFF, Lambert 93, altitudes en m),
        pour lire l'altitude le long du cours d'eau.

    Returns
    -------
    profil : pd.DataFrame
        Colonnes distance_exutoire (m, 0 à l'exutoire, mesurée le long du
        cours d'eau et non à vol d'oiseau) et altitude (m). Un point tous
        les 1 pixel de MNT environ.
    """


def tracer_profils_en_long(profils: dict[str, pd.DataFrame], chemin_figure: str) -> plt.Figure:
    """Superpose les profils en long des cours d'eau principaux.

    Parameters
    ----------
    profils : dict[str, pd.DataFrame]
        Clé = nom du bassin ("Ossau", "Haute-Soule"), valeur = sortie de
        extraire_profil_principal.
    chemin_figure : str
        Chemin de l'image à enregistrer (PNG).

    Returns
    -------
    profil_trace : plt.Figure
        Distance à l'exutoire (km) en abscisse, altitude (m) en ordonnée,
        une courbe par vallée.
    """
    fig, ax = plt.subplots()
    for nom, profil in profils.items():
        ax.plot(profil["distance_exutoire"] / 1000, profil["altitude"], label=nom)
    ax.set(xlabel="Distance à l'exutoire (km)", ylabel="Altitude (m)")
    ax.legend()
    fig.savefig(chemin_figure, bbox_inches="tight")
    return fig


# ---------------------------------------------------------------------------
# 11. Pente et aire drainée
# ---------------------------------------------------------------------------

def calculer_pente_aire(reseau_hydrographique: gpd.GeoDataFrame, chemin_mnt: str,
                        chemin_grille_aire_drainee: str) -> pd.DataFrame:
    """Calcule la pente et l'aire drainée de chaque pixel du réseau.

    L'aire drainée n'est pas recalculée : elle est lue dans la grille
    produite par le sous-groupe 1 (determination_aire_drainee) aux pixels
    du réseau. La pente d'un pixel est la norme du gradient
    de l'altitude (m/m). Les pixels de pente ou d'aire nulle sont écartés,
    car inutilisables en échelle log.

    Parameters
    ----------
    reseau_hydrographique : gpd.GeoDataFrame
        Lignes du réseau du bassin (Lambert 93), colonnes id et longueur_reseau,
        fournies par le sous-groupe 1 (extraire_reseau).
    chemin_mnt : str
        Chemin du MNT du bassin (GeoTIFF, Lambert 93, altitudes en m),
        pour calculer la pente.
    chemin_grille_aire_drainee : str
        Chemin de la grille d'aire drainée (GeoTIFF, Lambert 93, même grille
        que le MNT), sortie de determination_aire_drainee (sous-groupe 1).

    Returns
    -------
    pente_aire : pd.DataFrame
        Une ligne par pixel du réseau, colonnes aire_drainee (m2) et pente
        (sans unité, en m/m).
    """


def tracer_pente_aire(donnees: dict[str, pd.DataFrame], chemin_figure: str) -> plt.Figure:
    """Trace la pente en fonction de l'aire drainée, en échelles log.

    Parameters
    ----------
    donnees : dict[str, pd.DataFrame]
        Clé = nom du bassin, valeur = sortie de calculer_pente_aire.
    chemin_figure : str
        Chemin de l'image à enregistrer (PNG).

    Returns
    -------
    pente_aire_trace : plt.Figure
        Un panneau par vallée : aire drainée (m2) en abscisse, pente (m/m)
        en ordonnée, échelles logarithmiques.
    """
    fig, axes = plt.subplots(1, len(donnees), sharey=True, squeeze=False, figsize=(6 * len(donnees), 4))
    for ax, (nom, tableau) in zip(axes[0], donnees.items()):
        ax.loglog(tableau["aire_drainee"], tableau["pente"], ".", markersize=3)
        ax.set(title=nom, xlabel="Aire drainée (m²)")
    axes[0][0].set_ylabel("Pente (m/m)")
    fig.savefig(chemin_figure, bbox_inches="tight")
    return fig