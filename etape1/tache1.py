#Deaglan
import geopandas as gpd 
import numpy as np 
import matplotlib.pyplot as plt 


def determination_aire_drainee(chemin_mnt: str) -> str 
        """Déterminer l’aire drainée
        Parameters
        ----------
        chemin_mnt: str
                Chemin du MNT (GeoTIFF, Lambert 93, altitudes en m)
        Returns
        -------
        chemin_grille_aire_drainee : str
                chemin d'accès du fichier "grille aire drainée" (GeoTIFF, Lambert 93)
        """
        pass


def extraire_reseau(chemin_mnt: str, tableau_classement_seuil: np.ndarray) -> gpd.GeoDataFrame
        """Extrait le premier seuil d'aire drainée de "tableau_classement_seuil" et le réseau hydrographique d'un MNT.
        Parameters
        ----------
        chemin_mnt : str
                Chemin du MNT (GeoTIFF, Lambert 93, altitudes en m)
        tableau_classement_seuil : np.ndarray
                Tableau des différents seuils (en m2) classés (colonnes classement, seuil et longueur totale réseau)
        Returns
        -------
        reseau_hydrographique : gpd.GeoDataFrame
                Lignes du réseau (Lambert 93), colonnes id et longueur_m.
        """
        pass


def construction_figure(tableau_classement_seuil: np.ndarray, longueur_topage : float) -> plt.Figure
        """ Réaliser une figure montrant comment la longueur totale du réseau varie avec le seuil d’aire drainée, superposée avec la droite de référence de BD TOPAGE
        Parameters
        ----------
        tableau_classement_seuil : np.ndarray
                Tableau des différents seuils (en m2) classés (colonnes classement, seuil et longueur totale réseau)
        Returns
        -------
        figure1 : plt.Figure
                figure montrant comment la longueur totale du réseau varie avec le seuil d’aire drainée, superposée avec la droite de référence de BD TOPAGE
        """
        pass
