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
    # Étape 1 : lire les deux CSV (pas de ligne de titres, la colonne A sert de nom de ligne)
    ossau = pd.read_csv(chemin_csv_ossau, sep=";", header=None, names=["indicateur", "Ossau"], index_col="indicateur")
    haute_soule = pd.read_csv(chemin_csv_haute_soule, sep=";", header=None, names=["indicateur", "Haute-Soule"], index_col="indicateur")

    #Quand pandas lit un CSV, il pense par défaut que la première ligne contient les titres des colonnes
    #Sans header, pandas prend aire et 155000 comme titres de colonnes
    #index : nom des lignes, par défaut c'est (0,1,2...) mais nous on veut aire, altitude...
    #index_col=0 veut dire que la première colonne correspond aux noms des lignes

    # Étape 2 : joindre les deux tableaux sur le nom des indicateurs
    tableau = pd.merge(
        ossau, haute_soule,
        left_index=True, right_index=True,
        how="outer")

    #left_index=True, right_index=True veut dire : « aligne les deux tableaux en faisant correspondre 
    # les noms de lignes ».
    # how="outer" : garde toutes les lignes des deux tableaux. Si un indicateur existe d'un seul côté 
    # (par exemple troncon 7 seulement en Haute-Soule), la ligne est conservée et la case manquante est 
    # remplie par NaN (« pas de valeur »). Sans cette option, la valeur par défaut est "inner" : seules les
    # lignes présentes des deux côtés sont gardées.
    
    print(tableau)
    return tableau


tableau_comparatif("ossau_t.csv", "haute_soule_t.csv") #Il faudra écrire le chemin des tableaux 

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


