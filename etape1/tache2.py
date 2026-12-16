#Katya
import geopandas as gpd
from shapely.geometry import box
from pathlib import Path
import rasterio
from rasterio.merge import merge
from rasterio.mask import mask
import matplotlib.pyplot as plt

def lire_bassin(chemin_contour_bassin: str, vallee: str) -> gpd.GeoDataFrame:
    """Lire le shapefile et garder uniquement la vallée demandée (Lambert 93)."""
    bassins = gpd.read_file(chemin_contour_bassin).to_crs("EPSG:2154")#lire le document et crs(EPSG:2154) indique qu'il est en coordonnees lambert 
    bassin = bassins[bassins["vallee"] == vallee]#selectionne le bassin qui correspond au valee sohuaité et l'enregistre dans l'objet bassin
    return bassin


def mnt(dossier_dalles: str, chemin_contour_bassin: str, vallee: str, chemin_mnt: str) -> str:
    """Créer le MNT d'un bassin par vallée : assembler les dalles RGE ALTI 5 m.

    Parameters
    ----------
    dossier_dalles: str
        dossier contenant les dalles .asc (altitudes en m, Lambert 93)
    chemin_contour_bassin: str
        chemin du shapefile des bassins
    vallee: str
        nom de la vallée, soit "Ossau" soit "Haute-Soule"
    chemin_mnt: str
        chemin du GeoTIFF à créer

    Returns
    ----------
    chemin_mnt: str
        chemin du GeoTIFF créé -> localisation du MNT
    """
    # 1) lire le bassin de la vallée demandée
    bassin = lire_bassin(chemin_contour_bassin, vallee)# le bassin defini dans la fonction lire bassin

    # 2) rectangle qui entoure le bassin versant
    emprise = box(*bassin.total_bounds)# box crée le rectangle et a l'interieur il y a les limites=bounds du bassiin 

    # 3) choix des dalles qui touchent (intersectent) le bassin versant
    fichiers = []#objet qui va enregistrer le chemin de toutes les dalles qu' intersectent le bassin 
    for f in Path(dossier_dalles).rglob("*.asc"):# va a chercher dans tous les documents, ceux qui sont en asc =les dalles 
        with rasterio.open(f) as src:# c'est une boucle où f est une dalle donc ici je vais ouvrir les dalles pour faire le test d'intersection
            if box(*src.bounds).intersects(emprise):# si le rectangle qui correspond à la dalle intersecte le gros rectqngle du bassin
                fichiers.append(f) #je vais enregistrer le chemin de cette dalle
    if len(fichiers) == 0:
        raise ValueError("Aucune dalle ne touche le bassin ")

    # 4) assembler les dalles
    sources = [rasterio.open(f) for f in fichiers]#je vais ouvrir l'objet où j'ai enregistré le chemin des dalles qui forment le bassin 
    nodata = sources[0].nodata# nodata correspond aux espaces où on n'a pas de données, soit parce qu'ils ne sont pas disponibles soit parce qu'il n'y a rien 
    z, transform = merge(sources, dtype="float32")
    #z enregistre l'altitude, transform enregistre dans quelle partie de la carte cette altitude se trouve, dtype enregistre les altitudes comme decimaux avec 7 chiffres significatives 
    for s in sources:
        s.close()#fermer le dossier pour liberer de l'espace 

    # 5) écrire le GeoTIFF (les .asc n'ont pas de CRS : on impose Lambert 93)
    with rasterio.open(chemin_mnt, "w", driver="GTiff",
                       height=z.shape[1], width=z.shape[2], count=1,
                       dtype="float32", crs="EPSG:2154",
                       transform=transform, nodata=nodata) as dst:
        dst.write(z)

    return chemin_mnt
# comme il s'agit d'un nouveau objet on utilise w= écrire, w defini fonction en rasterio, si je veux lire j'utilise r. J'ouvre en mode écriture
# driver est le type de document que je vais enregistrer
# height=nb de lignes et width=nb de colonnes et on le précise pour creer le tableau geotiff de la taille correcte
#dst.write(z)ecrit les altitude dans le geotiff crée
def decouper(chemin_mnt: str, chemin_contour_bassin: str, vallee: str, chemin_decoupe: str) -> str:
    """Découper le MNT selon le contour du bassin.

    Parameters
    ----------
    chemin_mnt: str
        GeoTIFF du MNT assemblé
    chemin_bassin: str
        chemin du shapefile des bassins
    vallee: str
        nom de la vallée, soit "Ossau" soit "Haute-Soule"
    chemin_decoupe: str
        chemin du GeoTIFF découpé à créer

    Returns
    ----------
    chemin_decoupe: str
        chemin du GeoTIFF découpé -> MNT final du bassin
    """
    bassin = lire_bassin(chemin_contour_bassin, vallee)

    with rasterio.open(chemin_mnt) as src:#j'ouvre mon mnt créee et je le nomme src (source)
        z, transform = mask(src, bassin.geometry, crop=True, nodata=src.nodata)
        nodata = src.nodata
        dtype = src.dtypes[0]
        crs = src.crs
# tout les donnes je garde ceux de la source
    with rasterio.open(chemin_decoupe, "w", driver="GTiff",
                       height=z.shape[1], width=z.shape[2], count=1,
                       dtype=dtype, crs=crs,
                       transform=transform, nodata=nodata) as dst:
        dst.write(z)

    return chemin_decoupe

def visualiser(chemin_decoupe: str, chemin_contour_bassin: str, vallee: str) -> None:
    """Afficher le MNT découpé avec le contour du bassin."""
    bassin = lire_bassin(chemin_contour_bassin, vallee)

    with rasterio.open(chemin_decoupe) as src:
        z = src.read(1, masked=True)#lire le contour du bassin et cacher/ enlever les endroits où on n'a pas de donnees
        etendue = (src.bounds.left, src.bounds.right,
                   src.bounds.bottom, src.bounds.top)# comme en emprise mais icie je ne cree pas un rectangle je clarifie juste les limites 

    plt.imshow(z, extent=etendue, cmap="terrain")# dessiner le MNT avec les couleurs en fonction du relief 
    bassin.boundary.plot(ax=plt.gca(), color="red")# contour du bassin 
    plt.colorbar(label="Altitude (m)")# afficher barre avec le code de couleurs 
    plt.title(vallee)
    plt.show()
    
if __name__ == "__main__": 
    # pour tout le programme
    dossier_dalles = "H:\\TD_info\\donnees\\donnees_originales\\DEM\\DEM\\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\\RGEALTI\\1_DONNEES_LIVRAISON_2021-10-00009"
    chemin_contour_bassin = "H:\\TD_info\\donnees\\donnees_originales\\bassins_versants.shp"
    sortie_commun = "H:\\TD_info\\donnees\\donnees_calculees\\sorties_SG1\\"
    
    # MNT assemblés
    mnt_ossau = mnt(dossier_dalles, chemin_contour_bassin, "Ossau", sortie_commun + "mnt_ossautest.tif")
    mnt_soule = mnt(dossier_dalles, chemin_contour_bassin, "Haute-Soule", sortie_commun + "mnt_saouletest.tif")
    
    # MNT découpés
    mnt_coupe_ossau = decouper(mnt_ossau, chemin_contour_bassin, "Ossau", sortie_commun + "mnt_ossaucuttest.tif")
    mnt_coupe_soule = decouper(mnt_soule, chemin_contour_bassin, "Haute-Soule", sortie_commun + "mnt_saoulecuttest.tif")
    #visualiser
    visualiser(mnt_coupe_ossau,chemin_contour_bassin , "Ossau")
    visualiser(mnt_coupe_soule, chemin_contour_bassin,"Haute-Soule" )