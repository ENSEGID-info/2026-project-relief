#Katya
import geopandas as gpd
from shapely.geometry import box
from pathlib import Path
import rasterio
from rasterio.merge import merge
from rasterio.mask import mask
import matplotlib.pyplot as plt

def lire_bassin(chemin_bassin: str, vallee: str) -> gpd.GeoDataFrame:
    """Lire le shapefile et garder uniquement la vallée demandée (Lambert 93)."""
    bassins = gpd.read_file(chemin_bassin).to_crs("EPSG:2154")
    bassin = bassins[bassins["vallee"] == vallee]
    if len(bassin) == 0:
        raise ValueError(f"Aucun bassin pour vallee = {vallee!r}. "
                         f"Valeurs possibles : {list(bassins['vallee'].unique())}")
    return bassin


def mnt(dossier_dalles: str, chemin_bassin: str, vallee: str, chemin_mnt: str) -> str:
    """Créer le MNT d'un bassin par vallée : assembler les dalles RGE ALTI 5 m.

    Parameters
    ----------
    dossier_dalles: str
        dossier contenant les dalles .asc (altitudes en m, Lambert 93)
    chemin_bassin: str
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
    bassin = lire_bassin(chemin_bassin, vallee)

    # 2) rectangle correspondant au bassin versant
    emprise = box(*bassin.total_bounds)

    # 3) choix des dalles qui touchent le bassin versant
    fichiers = []
    for f in Path(dossier_dalles).rglob("*.asc"):
        with rasterio.open(f) as src:
            if box(*src.bounds).intersects(emprise):
                fichiers.append(f)
    if len(fichiers) == 0:
        raise ValueError("Aucune dalle ne touche le bassin : vérifier dossier_dalles")
    print(vallee, ":", len(fichiers), "dalles retenues")

    # 4) assembler les dalles
    sources = [rasterio.open(f) for f in fichiers]
    nodata = sources[0].nodata
    z, transform = merge(sources, dtype="float32")
    for s in sources:
        s.close()

    # 5) écrire le GeoTIFF (les .asc n'ont pas de CRS : on impose Lambert 93)
    with rasterio.open(chemin_mnt, "w", driver="GTiff",
                       height=z.shape[1], width=z.shape[2], count=1,
                       dtype="float32", crs="EPSG:2154",
                       transform=transform, nodata=nodata) as dst:
        dst.write(z)

    return chemin_mnt


def decouper(chemin_mnt: str, chemin_bassin: str, vallee: str, chemin_decoupe: str) -> str:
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
    bassin = lire_bassin(chemin_bassin, vallee)

    with rasterio.open(chemin_mnt) as src:
        z, transform = mask(src, bassin.geometry, crop=True, nodata=src.nodata)
        nodata = src.nodata
        dtype = src.dtypes[0]
        crs = src.crs

    with rasterio.open(chemin_decoupe, "w", driver="GTiff",
                       height=z.shape[1], width=z.shape[2], count=1,
                       dtype=dtype, crs=crs,
                       transform=transform, nodata=nodata) as dst:
        dst.write(z)

    return chemin_decoupe

def visualiser(chemin_decoupe: str, chemin_bassin: str, vallee: str) -> None:
    """Afficher le MNT découpé avec le contour du bassin."""
    bassin = lire_bassin(chemin_bassin, vallee)

    with rasterio.open(chemin_decoupe) as src:
        z = src.read(1, masked=True)
        etendue = (src.bounds.left, src.bounds.right,
                   src.bounds.bottom, src.bounds.top)

    plt.imshow(z, extent=etendue, cmap="terrain")
    bassin.boundary.plot(ax=plt.gca(), color="red")
    plt.colorbar(label="Altitude (m)")
    plt.title(vallee)
    plt.show()
# pour tout le programme
dossier_dalles = "H:\\TD_info\\donnees\\donnees_originales\\DEM\\DEM\\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\\RGEALTI\\1_DONNEES_LIVRAISON_2021-10-00009"
chemin_bassin = "H:\\TD_info\\donnees\\donnees_originales\\bassins_versants.shp"
sortie_commun = "H:\\TD_info\\donnees\\donnees_calculees\\"

# MNT assemblés
mnt_ossau = mnt(dossier_dalles, chemin_bassin, "Ossau", sortie_commun + "mnt_ossautest.tif")
mnt_soule = mnt(dossier_dalles, chemin_bassin, "Haute-Soule", sortie_commun + "mnt_saouletest.tif")

# MNT découpés
mnt_coupe_ossau = decouper(mnt_ossau, chemin_bassin, "Ossau", sortie_commun + "mnt_ossaucuttest.tif")
mnt_coupe_soule = decouper(mnt_soule, chemin_bassin, "Haute-Soule", sortie_commun + "mnt_saoulecuttest.tif")
#visualiser
visualiser(mnt_coupe_ossau, chemin_bassin, "Ossau")
visualiser(mnt_coupe_soule, chemin_bassin,"Haute-Soule" )