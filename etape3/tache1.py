#Pauline 

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import rasterio

# 9. Tableau comparatif des deux vallées

def tableau_comparatif(chemin_csv_ossau: str, chemin_csv_haute_soule: str) -> pd.DataFrame:
    """Rassemble les indicateurs des deux bassins dans un tableau comparatif.

    Parameters
    ----------
    chemin_csv_ossau : str
        CSV des indicateurs de l'Ossau (une ligne, produit par l'étape 2).
    chemin_csv_haute_soule : str
        CSV des indicateurs de la Haute-Soule (idem).

    Returns
    -------
    tableau : pd.DataFrame
        Une ligne par indicateur, colonnes Ossau, Haute-Soule et
        ecart_relatif (%, Haute-Soule par rapport à Ossau).
    """
    donnees = pd.concat([pd.read_csv(chemin_csv_ossau), pd.read_csv(chemin_csv_haute_soule)])
    tableau = donnees.set_index("nom").T
    tableau.columns.name = None
    # un ordre de Strahler absent d'une vallée signifie 0 tronçon
    ordres = tableau.index.str.startswith("nb_troncons_ordre_")
    tableau.loc[ordres] = tableau.loc[ordres].fillna(0)
    tableau["ecart_relatif"] = (
        (tableau["Haute-Soule"] - tableau["Ossau"]) / tableau["Ossau"].replace(0, np.nan) * 100
    )
    return tableau


# 12. Courbes hypsométriques

def altitudes_et_surfaces(chemin_mnt: str) -> pd.DataFrame:
    """Altitude (m) et surface cumulée au-dessus de cette altitude (km²).

    Parameters
    ----------
    chemin_mnt : str
        Chemin du MNT du bassin.

    Returns
    -------
    donnees_hypsometriques : pd.DataFrame
        Colonnes altitude_m et surface_km2.
    """
    # Lire le MNT, la valeur "pas de données" et la taille d'un pixel
    with rasterio.open(chemin_mnt) as src:
        mnt = src.read(1).astype(float)
        nodata = src.nodata
        surface_pixel = abs(src.res[0] * src.res[1])   # en m² (ex. 5 x 5 = 25)

    if nodata is not None:
        mnt[mnt == nodata] = np.nan

    altitudes = mnt[~np.isnan(mnt)]

    # Trier du plus haut au plus bas, puis cumuler la surface
    altitudes_triees = np.sort(altitudes)[::-1]
    n = len(altitudes_triees)
    surface_km2 = np.arange(1, n + 1) * surface_pixel / 1e6

    return pd.DataFrame({
        "altitude_m": altitudes_triees,
        "surface_km2": surface_km2,
    })


def tracer_courbes_vallees(donnees_ossau: pd.DataFrame, donnees_haute_soule: pd.DataFrame, chemin_figure: str) -> plt.Figure:
    """Trace les courbes hypsométriques des deux bassins sur une même figure.

    Parameters
    ----------
    donnees_ossau : pd.DataFrame
        Sortie de altitudes_et_surfaces pour l'Ossau.
    donnees_haute_soule : pd.DataFrame
        Sortie de altitudes_et_surfaces pour la Haute-Soule.
    chemin_figure : str
        Chemin de l'image à enregistrer (PNG).

    Returns
    -------
    courbe_hypsos : plt.Figure
        Surface abscisse, altitude en ordonnée, une courbe par vallée.
    """
    fig = plt.figure(figsize=(6, 5))

    plt.plot(donnees_ossau["surface_km2"], donnees_ossau["altitude_m"], label="Ossau")
    plt.plot(donnees_haute_soule["surface_km2"], donnees_haute_soule["altitude_m"], label="Haute-Soule")

    plt.xlabel("Surface au-dessus de l'altitude (km²)")
    plt.ylabel("Altitude (m)")
    plt.title("Courbes hypsométriques")
    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.savefig(chemin_figure, dpi=150, bbox_inches="tight")
    return fig

if __name__=="__main__":
    ossau = altitudes_et_surfaces(r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_ossaucuttest.tif")
    haute_soule = altitudes_et_surfaces(r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_saoulecuttest.tif")

    tracer_courbes_vallees(ossau, haute_soule, "courbes_hypsometriques.png")
    plt.show()


