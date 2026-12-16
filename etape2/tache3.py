#Freia CHERIT*
#Extraction des données de tronçons de cours d’eau et carte des ordres de Strahler#

import pandas as pd 
import numpy as np 
import rasterio as ra
import topotoolbox as ttb
import matplotlib.pyplot as plt

##FONCTION 1                CSV 

def extraire_reseau(chemin_mnt: str, tableau_classement_seuil: np.ndarray):
        tableau = np.asarray(tableau_classement_seuil, dtype=float)
        seuil_m2 = tableau[np.argmin(tableau[:, 0]), 1]

        mnt = ttb.read_tif(chemin_mnt)
        ecoulement = ttb.FlowObject(mnt)
        reseau = ttb.StreamObject(ecoulement, units="m2", threshold=seuil_m2)
    
        reseau_hydrographique = reseau.to_geodataframe()
        reseau_hydrographique = reseau_hydrographique.set_crs("EPSG:2154", allow_override=True)
        demi = mnt.cellsize / 2
        reseau_hydrographique["geometry"] = reseau_hydrographique.translate(demi, -demi)
        reseau_hydrographique["id"] = np.arange(len(reseau_hydrographique))
        reseau_hydrographique["longueur_reseau"] = reseau_hydrographique.geometry.length
    
        return (reseau_hydrographique[["id", "longueur_reseau", "geometry"]])


def ordres_streamorder(chemin_mnt, seuil_m2):
    mnt = ttb.read_tif(chemin_mnt)
    s = ttb.StreamObject(ttb.FlowObject(mnt), units="m2", threshold=float(seuil_m2))
    o = s.streamorder()
    segments = s.xy()          # liste de listes de (x, y)
    ordres = s.xy((o, o))      # même structure, avec l'ordre à la place de x et y

    demi = mnt.cellsize / 2    # même recentrage qu'à l'étape 1
    dico = {}
    for seg_xy, seg_o in zip(segments, ordres):
        for (a, b), (v, _) in zip(seg_xy, seg_o):
            dico[(round(float(a) + demi, 3), round(float(b) - demi, 3))] = int(v)
    return dico


    
def calcul_ordres(reseau_hydrographique, ordres_noeuds):
    """Découpe le réseau en tronçons (confluence -> confluence) et leur
    attribue l'ordre de Strahler lu dans ordres_noeuds.

    reseau_hydrographique : gpd.GeoDataFrame (un chemin par source)
    ordres_noeuds : dict {(x, y): ordre}, fourni par ordres_streamorder()
    Retourne un gpd.GeoDataFrame : id, ordre_strahler, geometry.
    """
    def cle(p):
        return (round(p[0], 3), round(p[1], 3))

    # 1. Graphe : point -> point aval (None = sortie du bassin)
    aval = {}
    for geom in reseau_hydrographique.geometry:
        coords = geom.coords
        prev = cle(coords[0])
        if prev in aval:
            continue
        fini = False
        for k in range(1, len(coords)):
            cur = cle(coords[k])
            aval[prev] = cur
            if cur in aval:          # le reste de l'aval est déjà connu
                fini = True
                break
            prev = cur
        if not fini:
            aval[prev] = None

    # 2. Nombre de points amont de chaque point
    nb_amont = dict.fromkeys(aval, 0)
    for p, q in aval.items():
        if q is not None:
            nb_amont[q] += 1

       # 3. Découpage en tronçons
    lignes = []
    for d in aval:
        if nb_amont[d] == 1 or aval[d] is None:
            continue
        pts = [d]
        cur = d
        while aval[cur] is not None:
            cur = aval[cur]
            pts.append(cur)
            if nb_amont[cur] != 1:   # confluence : fin du tronçon
                break
        if len(pts) < 2:
            continue
        xy = np.array(pts)
        longueur = np.sqrt((np.diff(xy, axis=0) ** 2).sum(axis=1)).sum()
        lignes.append({"ordre_strahler": ordres_noeuds[d],
                       "longueur_m": longueur,
                       "x_amont": pts[0][0], "y_amont": pts[0][1],
                       "x_aval": pts[-1][0], "y_aval": pts[-1][1],
                       "points": pts})

    res = pd.DataFrame(lignes)
    res.insert(0, "id", np.arange(len(res)))
    return res


def tab_troncon(reseau_hydrographique, calcul_ordres, chemin_mnt, seuil_m2):
    ordres_noeuds = ordres_streamorder(chemin_mnt, seuil_m2)
    t = calcul_ordres(reseau_hydrographique, ordres_noeuds)

    amont = list(zip(t["x_amont"], t["y_amont"]))
    aval = list(zip(t["x_aval"], t["y_aval"]))
    with ra.open(chemin_mnt) as mnt:
        alt_amont = np.array([v[0] for v in mnt.sample(amont)], dtype=float)
        alt_aval = np.array([v[0] for v in mnt.sample(aval)], dtype=float)

    longueur = t["longueur_m"].values
    pente = np.where(longueur > 0,
                     (alt_amont - alt_aval) / np.where(longueur > 0, longueur, 1),
                     np.nan)

    return pd.DataFrame({"id": t["id"].values,
                         "ordre_strahler": t["ordre_strahler"].values,
                         "longueur_m": longueur,
                         "pente_m_m": pente})





##FONCTION 2         CARTE


from matplotlib.collections import LineCollection
from matplotlib.colors import LightSource, Normalize

#ca fonctionne comme gpd

def carte_ordres_Strahler(troncons, chemin_mnt, titre="", fichier=None):
    """Carte des ordres de Strahler, avec le relief du MNT en fond.

    troncons : DataFrame renvoyé par calcul_ordres (colonnes 'ordre_strahler' et 'points')
    chemin_mnt : MNT utilisé comme fond de carte
    fichier : chemin d'enregistrement de la figure (png), optionnel
    """
    fig, ax = plt.subplots(figsize=(10, 10))

    # fond : ombrage du MNT (sous-échantillonné pour aller vite)
    with ra.open(chemin_mnt) as src:
        facteur = max(1, src.width // 1500)
        z = src.read(1, out_shape=(src.height // facteur, src.width // facteur)).astype(float)
        z[z == src.nodata] = np.nan
        b = src.bounds
        pas = src.res[0] * facteur
    ombre = LightSource(azdeg=315, altdeg=45).hillshade(np.nan_to_num(z), dx=pas, dy=pas)
    ax.imshow(ombre, cmap="gray", extent=(b.left, b.right, b.bottom, b.top), alpha=0.6)

    # tronçons : les petits ordres d'abord, pour que les gros passent par-dessus
    t = troncons.sort_values("ordre_strahler")
    lignes = [np.array(p) for p in t["points"]]
    ordres = t["ordre_strahler"].values
    norme = Normalize(vmin=1, vmax=ordres.max())
    couleurs = plt.cm.plasma_r(norme(ordres))
    epaisseurs = 0.3 + 0.6 * ordres

    ax.add_collection(LineCollection(lignes, colors=couleurs, linewidths=epaisseurs))

    # légende : un trait par ordre
    for o in range(1, int(ordres.max()) + 1):
        ax.plot([], [], color=plt.cm.plasma_r(norme(o)), linewidth=0.3 + 0.6 * o,
                label=f"Ordre {o}")
    ax.legend(title="Ordre de Strahler", loc="lower right")

    ax.set_xlim(b.left, b.right)
    ax.set_ylim(b.bottom, b.top)
    ax.set_aspect("equal")
    ax.set_xlabel("X (m, Lambert 93)")
    ax.set_ylabel("Y (m, Lambert 93)")
    ax.set_title(titre or "Ordres de Strahler")

    if fichier:
        fig.savefig(fichier, dpi=200, bbox_inches="tight")
    return fig








##             RESULTATS AFFICHES




import os

if __name__ == "__main__":
    mnts = {"Ossau": r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_ossaucuttest.tif",
            "Haute-Soule": r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG1\mnt_saoulecuttest.tif"}
    dossier_sortie = r"H:\TD_info\donnees\Relief\donnees_calculees\sorties_SG2"

    tableaux = []
    for nom, chemin in mnts.items():
        seuil = np.array([[0, 100000]])
        reseau = extraire_reseau(chemin, seuil)

        ordres_noeuds = ordres_streamorder(chemin, float(seuil[0, 1]))
        t = calcul_ordres(reseau, ordres_noeuds)

        tab = tab_troncon(reseau, calcul_ordres, chemin, float(seuil[0, 1]))
        tab["vallée"] = nom
        tableaux.append(tab)

        carte_ordres_Strahler(
            t, chemin,
            titre=f"Ordres de Strahler : {nom}",
            fichier=os.path.join(dossier_sortie, f"carte_strahler_{nom}.png"))

    tab_final = pd.concat(tableaux, ignore_index=True)
    print(tab_final.groupby("vallée").size())
    tab_final.to_csv(os.path.join(dossier_sortie, "tableau_troncons.csv"), index=False)
    plt.show()