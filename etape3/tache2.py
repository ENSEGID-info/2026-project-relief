import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import rasterio
from rasterio.features import rasterize
from shapely.geometry import LineString

# 10. Profils en long des cours d'eau principaux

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
    lignes = reseau_hydrographique.explode(index_parts=False).geometry

    # un nœud par sommet : un affluent peut rejoindre le milieu d'une ligne
    G = nx.Graph()
    for ligne in lignes:
        pts = list(ligne.coords)
        for a, b in zip(pts, pts[1:]):
            G.add_edge(a, b, longueur=np.hypot(b[0] - a[0], b[1] - a[1]))
    G = G.subgraph(max(nx.connected_components(G), key=len))  # réseau principal
    bouts = [n for n, nb_voisins in G.degree if nb_voisins == 1]

    with rasterio.open(chemin_mnt) as mnt:
        z_bouts = np.ma.array([v[0] for v in mnt.sample(bouts, masked=True)])
        sortie = bouts[int(z_bouts.argmin(fill_value=np.inf))]
        distance, chemins = nx.single_source_dijkstra(G, sortie, weight="longueur")
        source = max(bouts, key=lambda n: distance.get(n, 0))
        cours = LineString(chemins[source])  # orienté de l'exutoire vers la source

        distances = np.arange(0, cours.length, mnt.res[0])
        points = [cours.interpolate(d).coords[0] for d in distances]
        altitudes = [v[0] for v in mnt.sample(points)]

    return pd.DataFrame({"distance_exutoire": distances, "altitude": altitudes})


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
    for nom, profil in profils.items():  # parcourt chaque bassin : son nom et son profil
        ax.plot(profil["distance_exutoire"] / 1000, profil["altitude"], label=nom)  # trace altitude en fonction de la distance (convertie de m en km), étiquetée avec le nom du bassin
    ax.set(xlabel="Distance à l'exutoire (km)", ylabel="Altitude (m)")
    ax.legend()
    fig.savefig(chemin_figure, bbox_inches="tight")  # enregistre l'image en PNG, en rognant les marges inutiles
    return fig


# 11. Pente et aire drainée

def calculer_pente_aire(reseau_hydrographique: gpd.GeoDataFrame, chemin_mnt: str,chemin_grille_aire_drainee: str) -> pd.DataFrame:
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
    with rasterio.open(chemin_mnt) as mnt, rasterio.open(chemin_grille_aire_drainee) as grille:
        if grille.shape != mnt.shape or not np.allclose(grille.bounds, mnt.bounds):
            raise ValueError("La grille d'aire drainée n'est pas sur la même grille que le MNT.")
        z = mnt.read(1, masked=True).astype(float).filled(np.nan)  # lit la bande 1 du MNT, convertit en flottants, et remplace les pixels sans données par NaN
        aire = grille.read(1)

        dz_dy, dz_dx = np.gradient(z, mnt.res[0])  # variation d'altitude par mètre selon y (lignes) puis x (colonnes), avec un pas = taille du pixel
        pente = np.hypot(dz_dx, dz_dy)  # norme du gradient : racine de dz_dx² + dz_dy²

        sur_reseau = rasterize(reseau_hydrographique.geometry, out_shape=z.shape,transform=mnt.transform, dtype="uint8").astype(bool)  # dessine les lignes du réseau sur une grille de même forme que le MNT (1 sur le réseau, 0 ailleurs), puis convertit en booléens

    tableau = pd.DataFrame({"aire_drainee": aire[sur_reseau], "pente": pente[sur_reseau]})  # ne garde que les valeurs d'aire et de pente aux pixels du réseau
    return tableau[(tableau > 0).all(axis=1)].reset_index(drop=True)  # > 0 pour pouvoir passer en log : garde les lignes où les deux valeurs sont > 0 (les NaN sont aussi écartés), et renumérote les lignes de 0 à n-1


def tracer_pente_aire(donnees: dict[str, pd.DataFrame], chemin_figure2: str) -> plt.Figure:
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
    fig.savefig(chemin_figure2, bbox_inches="tight")
    return fig

# 11bis pente et aire drainée du bassin

def calculer_pente_aire_bassin(chemin_mnt: str, chemin_grille_aire_drainee: str) -> pd.DataFrame:
    """Calcule la pente et l'aire drainée de chaque pixel du bassin.

    Contrairement à calculer_pente_aire, aucun filtre sur le réseau : tous les
    pixels (versants et chenaux) sont gardés. Les pixels de pente ou d'aire
    nulle ou sans donnée sont écartés, car inutilisables en échelle log.

    Parameters
    ----------
    chemin_mnt : str
        Chemin du MNT du bassin (GeoTIFF, Lambert 93, altitudes en m).
    chemin_grille_aire_drainee : str
        Chemin de la grille d'aire drainée (GeoTIFF, même grille que le MNT).

    Returns
    -------
    pente_aire : pd.DataFrame
        Une ligne par pixel du bassin, colonnes aire_drainee (m2) et pente (m/m).
    """
    with rasterio.open(chemin_mnt) as mnt, rasterio.open(chemin_grille_aire_drainee) as grille:
        if grille.shape != mnt.shape or not np.allclose(grille.bounds, mnt.bounds):
            raise ValueError("La grille d'aire drainée n'est pas sur la même grille que le MNT.")
        z = mnt.read(1, masked=True).astype(float).filled(np.nan)
        aire = grille.read(1).astype(float)  # lit la grille d'aire drainée en flottants

        dz_dy, dz_dx = np.gradient(z, mnt.res[0])
        pente = np.hypot(dz_dx, dz_dy)

    tableau = pd.DataFrame({"aire_drainee": aire.ravel(), "pente": pente.ravel()})  # met tous les pixels à plat : une ligne par pixel du bassin
    return tableau[(tableau > 0).all(axis=1)].reset_index(drop=True)


def tracer_pente_aire_bassin(donnees: dict[str, pd.DataFrame], chemin_figure: str,donnees_reseau: dict[str, pd.DataFrame] | None = None) -> plt.Figure:
    """Trace la pente en fonction de l'aire drainée pour tous les pixels du bassin.

    Parameters
    ----------
    donnees : dict[str, pd.DataFrame]
        Clé = nom du bassin, valeur = sortie de calculer_pente_aire_bassin.
    chemin_figure : str
        Chemin de l'image à enregistrer (PNG).
    donnees_reseau : dict[str, pd.DataFrame] | None
        Si fourni (sortie de calculer_pente_aire), les pixels du réseau sont
        superposés en couleur pour les distinguer des versants.

    Returns
    -------
    fig : plt.Figure
        Un panneau par vallée : aire drainée (m2) en abscisse, pente (m/m)
        en ordonnée, échelles logarithmiques. Densité de pixels en niveaux de gris
        et pente médiane par classe d'aire en rouge.
    """
    fig, axes = plt.subplots(1, len(donnees), sharey=True, squeeze=False, figsize=(7 * len(donnees), 4.5))
    for ax, (nom, tableau) in zip(axes[0], donnees.items()):
        hb = ax.hexbin(tableau["aire_drainee"], tableau["pente"], xscale="log", yscale="log",
                       bins="log", gridsize=40, mincnt=1, cmap="Greys")  # carte de densité en hexagones (trop de pixels pour des points) ; couleur = nombre de pixels en échelle log
        fig.colorbar(hb, ax=ax, label="Nombre de pixels (échelle log)")  # échelle de couleur de la densité

        classes = np.logspace(np.log10(tableau["aire_drainee"].min()),
                              np.log10(tableau["aire_drainee"].max()), 15)  # 14 classes d'aire de largeur constante en échelle log
        mediane = tableau.groupby(pd.cut(tableau["aire_drainee"], classes), observed=True).median()  # médiane de l'aire et de la pente dans chaque classe non vide
        ax.plot(mediane["aire_drainee"], mediane["pente"], "r-o", markersize=4, label="Médiane par classe d'aire")  # courbe médiane en rouge

        if donnees_reseau is not None:
            reseau = donnees_reseau[nom]
            ax.plot(reseau["aire_drainee"], reseau["pente"], ".", color="tab:blue", markersize=3, alpha=0.7, label="Pixels du réseau")  # superpose les pixels du réseau en bleu

        ax.set(title=nom, xlabel="Aire drainée (m²)")
        ax.legend()
    axes[0][0].set_ylabel("Pente (m/m)")
    fig.savefig(chemin_figure, bbox_inches="tight")
    return fig

# Fonction rassemblant tout pour faire les graphiques

def produire_figures(reseaux: dict[str, gpd.GeoDataFrame], chemins_mnt: dict[str, str], chemins_aire: dict[str, str], dossier_sortie: str = ".") -> None:
    """Calcule puis trace les profils en long et les relations pente-aire.

    Parameters
    ----------
    reseaux : dict[str, gpd.GeoDataFrame]
        Clé = nom du bassin ("Ossau", "Haute-Soule"), valeur = réseau du bassin.
    chemins_mnt : dict[str, str]
        Clé = nom du bassin, valeur = chemin du MNT du bassin.
    chemins_aire : dict[str, str]
        Clé = nom du bassin, valeur = chemin de la grille d'aire drainée.
    dossier_sortie : str
        Dossier où enregistrer les deux figures PNG.
    """
    profils = {nom: extraire_profil_principal(reseaux[nom], chemins_mnt[nom]) for nom in reseaux}  # section 10 : un profil (DataFrame) par bassin, rangé dans un dict
    tracer_profils_en_long(profils, f"{dossier_sortie}/profils_en_long.png")  # trace les profils superposés et enregistre la figure

    donnees = {nom: calculer_pente_aire(reseaux[nom], chemins_mnt[nom], chemins_aire[nom]) for nom in reseaux}  # section 11 : un tableau aire/pente par bassin, rangé dans un dict
    tracer_pente_aire(donnees, f"{dossier_sortie}/pente_aire.png")  # trace un panneau par bassin et enregistre la figure

    donnees_bassin = {nom: calculer_pente_aire_bassin(chemins_mnt[nom], chemins_aire[nom]) for nom in reseaux}  # section 11 bis : pente et aire de tous les pixels de chaque bassin
    tracer_pente_aire_bassin(donnees_bassin, f"{dossier_sortie}/pente_aire_bassin.png", donnees)  # trace la densité de pixels, la médiane, et superpose les pixels du réseau (déjà calculés ci-dessus)

#Appel de la fonction finale

if __name__ == "__main__":
    reseaux = {  
        "Ossau": gpd.read_file("reseau_ossau.shp"),
        "Haute-Soule": gpd.read_file("reseau_haute_soule.shp"),
    }
    chemins_mnt = {"Ossau": "mnt_ossau.tif", "Haute-Soule": "mnt_haute_soule.tif"}
    chemins_aire = {"Ossau": "mnt_ossau_aire_drainee.tif", "Haute-Soule": "mnt_haute_soule_aire_drainee.tif"}
    produire_figures(reseaux, chemins_mnt, chemins_aire)
    plt.show()