#Pauline 

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt


# 9. Tableau comparatif des deux vallées

def tableau_comparatif(chemin_csv_ossau: str,chemin_csv_haute_soule: str) -> pd.DataFrame:
    """Rassemble les indicateurs des deux bassins dans un tableau comparatif.

    Parameters
    ----------
    chemin_csv_ossau : str
        Chemin du CSV des indicateurs de l'Ossau (sous-groupe 2).
    chemin_csv_haute_soule : str
        Chemin du CSV des indicateurs de la Haute-Soule (sous-groupe 2).

    Returns
    -------
    tableau : pd.DataFrame
        Une ligne par indicateur, colonnes Ossau, Haute-Soule et ecart_relatif (écart relatif entre les deux bassins, en %).
    """
    pass

# 12. Courbes hypsométriques

def repartition_des_altitudes(chemin_mnt: str) -> pd.DataFrame:
    """Calcule la répartition des altitudes d'un bassin à partir de son MNT.

    Parameters
    ----------
    chemin_mnt : str
        Chemin du MNT du bassin.

    Returns
    -------
    donnees_hypsometriques : pd.DataFrame
        Colonnes altitude_relative et surface_relative.
    """
    pass


def tracer_courbes_hypsometriques(donnees_ossau: pd.DataFrame, donnees_haute_soule: pd.DataFrame, chemin_figure: str) -> plt.Figure:
    """Trace les courbes hypsométriques des deux bassins sur une même figure.

    Parameters
    ----------
    donnees_ossau : pd.DataFrame
        Sortie de repartition_des_altitudes pour l'Ossau.
    donnees_haute_soule : pd.DataFrame
        Sortie de repartition_des_altitudes pour la Haute-Soule.
    chemin_figure : str
        Chemin de l'image à enregistrer (PNG).

    Returns
    -------
    courbe_hypsos : plt.Figure
        Surface relative en abscisse, altitude relative en ordonnée, une courbe par vallée.
    """
    pass


