#Katya
import geopandas as gpd
from shapely.geometry import box 
from pathlib import Path
from rasterio import rasterio
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.mask import mask 

 
def mnt(dossier_dalles: str, 
        chemin_bassin: str,vallee:str, chemin_mnt: str) -> str:
    """Créer le MNT d'un bassin par valéle : assembler les dalles RGE ALTI 5 m.
    asc rasterio, créer tiff, remplissage tool box 
    Parameters
    ----------
    dossier_dalles: str
        dossier contenant les dalles .asc (altitudes en m, Lambert 93)
    bassin: gpd.GeoDataFrame
        contour du bassin (une seule ligne, Lambert 93)
    chemin_mnt: str
        chemin du GeoTIFF à créer
    vallee: str
        nom du vallee, soil ossau soit hautesaoule

    Returns
    ----------
    chemin_mnt: str
        chemin du GeoTIFF créé -> localisation du MNT
    """
    
    # 1) Lire le shapefile (une fois, au debut)
    bassins = gpd.read_file(chemin_bassin).to_crs("EPSG:2154")
    bassin= bassins[bassins["vallee"]==vallee]
    
    #creation du rectangle correspondant au bassin versant 
    emprise= box(*bassin.total_bounds )
    #choix de dalles qui sont a l interieur du bassin versant
    fichiers = []
    for f in Path(dossier_dalles).rglob("*.asc"): 
        with rasterio.open(f ) as src:
            if box(*src.bounds ).intersects(emprise):
                    fichiers.append(f)
    #merge les dalles qui forment le bassin versant
    sources = [rasterio.open(f) for f in fichiers]
    z  , transform  = merge( sources, dtype="float32") 
    for s in sources:
        s.close() 
    #Geotiff
    with rasterio.open(chemin_mnt, "w"  , driver ="GTiff", height=z.shape[1], width=z.shape[2],  count=1  , dtype="float32", crs="EPSG:2154"  , transform=transform, nodata=-99999) as dst:
            dst.write(z)
     
    return chemin_mnt 
def decouper(chemin_mnt: str, chemin_bassin:str, chemin_decoupe: str) -> str:
    """Découper le MNT selon le contour du bassin.

    Parameters
    ----------
    chemin_mnt: str
        GeoTIFF du MNT assemblé
    bassin: str
        chemin pour aller contour du bassin (Lambert 93)
    chemin_decoupe: str
        chemin du GeoTIFF découpé à créer

    Returns
    ----------
    chemin_decoupe: str
        chemin du GeoTIFF découpé -> MNT final du bassin
    """
    with rasterio.open(chemin_mnt) as src:
         z, transform = mask (src, bassin.geometry , crop=True , nodata=src.nodata)
         nodata=src.nodata
         dtype=src.dtypes[0]
         crs=src.crs

    with rasterio.open(chemin_decoupe, "w", driver="GTiff", height=z.shape[1],width=z.shape[2],count=1,dtype=dtype,crs=crs,transform=transform,nodata=nodata) as dst:
        dst.write(z)

    return chemin_decoupe
dossier_dalles = "H:\\TD_info\donnees\\donnees_originales\\DEM\\DEM\\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\\RGEALTI\\1_DONNEES_LIVRAISON_2021-10-00009"
chemin_bassin = "H:\\TD_info\\donnees\\donnees_originales\\bassins_versants.shp"

 # 2)separer les bassins 
hautesaoule = bassin[bassin["vallee"] == "Haute-Soule"]
ossau=bassin[bassin["vallee"] == "Ossau"]
# mnt
sortie_commun = "H:\\TD_info\\donnees\\donnees_calculees\\"
mnt_ossau=mnt(dossier_dalles, ossau , sortie_commun+"mnt_ossautest.tif")
mnt_saoule=mnt(dossier_dalles, hautesaoule , sortie_commun+"mnt_saouletest.tif")
mnt_coupee_ossau=decouper(mnt_ossau,ossau,sortie_commun+"mnt_ossaucuttest.tif")
mnt_coupee_saoule=decouper(mnt_saoule,hautesaoule,sortie_commun+"mnt_saoulecuttest.tif")

 
