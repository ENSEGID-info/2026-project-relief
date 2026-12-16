#Deaglan
import os
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import topotoolbox as ttb


def determination_aire_drainee(chemin_mnt: str):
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
        mnt = ttb.read_tif(chemin_mnt)
        ecoulement = ttb.FlowObject(mnt)
        grille_aire = ecoulement.flow_accumulation()
        grille_aire.z = grille_aire.z * mnt.cellsize ** 2
        grille_aire.z[np.isnan(mnt.z)] = np.nan
    
        dossier_sortie = r"H:\TD_info\donnees\donnees_calculees"
        nom_mnt = os.path.splitext(os.path.basename(chemin_mnt))[0]
        chemin_grille_aire_drainee = os.path.join(dossier_sortie, nom_mnt + "_aire_drainee.tif")
        ttb.write_tif(grille_aire, chemin_grille_aire_drainee)

        return chemin_grille_aire_drainee


def extraire_reseau(chemin_mnt: str, tableau_classement_seuil: np.ndarray, chemin_reseau_hydrographique : str):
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
                Lignes du réseau (Lambert 93), colonnes id et longueur_reseau.
        """
        tableau = np.asarray(tableau_classement_seuil, dtype=float)
        seuil_m2 = tableau[np.argmin(tableau[:, 0]), 1]
    
        mnt = ttb.read_tif(chemin_mnt)
        ecoulement = ttb.FlowObject(mnt)
        reseau = ttb.StreamObject(ecoulement, units="m2", threshold=seuil_m2)
    
        reseau_hydrographique = reseau.to_geodataframe()
        reseau_hydrographique = reseau_hydrographique.set_crs("EPSG:2154", allow_override=True)
        # topotoolbox place les sommets au coin haut-gauche des pixels : on recentre
        demi = mnt.cellsize / 2
        reseau_hydrographique["geometry"] = reseau_hydrographique.translate(demi, -demi)
        reseau_hydrographique["seuil_m2"] = seuil_m2  # relu par l'étape 2
        reseau_hydrographique["id"] = np.arange(len(reseau_hydrographique))
        reseau_hydrographique["longueur_reseau"] = reseau_hydrographique.geometry.length
        reseau_hydrographique = reseau_hydrographique[["id", "longueur_reseau", "seuil_m2", "geometry"]]
        reseau_hydrographique.to_file(chemin_reseau_hydrographique, driver="GPKG")
        return reseau_hydrographique


def construction_figure(tableau_classement_seuil: np.ndarray, longueur_topage : float):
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
        tableau = np.asarray(tableau_classement_seuil, dtype=float)
        ordre = np.argsort(tableau[:, 1])
        seuils = tableau[ordre, 1]
        longueurs_km = tableau[ordre, 2] / 1000
        valide = longueurs_km > 0

        premier = tableau[np.argmin(tableau[:, 0])]
        seuil_retenu = f"{premier[1]:,.0f}".replace(",", " ")

        figure1, ax = plt.subplots(figsize=(8, 5))
        ax.plot(seuils[valide], longueurs_km[valide], "o-", label="Réseau extrait du MNT")
        ax.axhline(longueur_topage / 1000, color="red", linestyle="--", label="BD TOPAGE")
        ax.plot(premier[1], premier[2] / 1000, "k*", markersize=15,
            label=f"Seuil retenu : {seuil_retenu} m²")

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Seuil d'aire drainée (m²)")
        ax.set_ylabel("Longueur totale du réseau (km)")
        ax.set_title("Longueur du réseau selon le seuil d'aire drainée")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
        figure1.tight_layout()

        return figure1
    


