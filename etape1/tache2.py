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
        chemin_bassin: str, 
        chemin_mnt: str) -> str:
    """Créer le MNT d'un bassin : assembler les dalles RGE ALTI 5 m.
    asc rasterio, créer tiff, remplissage tool box 
    Parameters
    ----------
    dossier_dalles: str
        dossier contenant les dalles .asc (altitudes en m, Lambert 93)
    bassin: gpd.GeoDataFrame
        contour du bassin (une seule ligne, Lambert 93)
    chemin_mnt: str
        chemin du GeoTIFF à créer

    Returns
    ----------
    chemin_mnt: str
        chemin du GeoTIFF créé -> localisation du MNT
    """
    
    # 1) Leer el shapefile (una vez, al principio)
    bassin = gpd.read_file(chemin_bassin).to_crs("EPSG:2154")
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

dossier_dalles = "H:\\TD_info\donnees\\Donnees_Projets_Info_1A\\DEM\\DEM\\RGEALTI_2-0_5M_ASC_LAMB93-IGN69_D064_2021-04-19\\RGEALTI\\1_DONNEES_LIVRAISON_2021-10-00009"
chemin_bassin = "H:\\TD_info\\donnees\\Donnees_Projets_Info_1A\\bassins_versants.shp"
chemin_mnt = "H:\\TD_info\\donnees\\Donnees_Projets_Info_1A\\mnt_test1.tif"
mnt(dossier_dalles, chemin_bassin, chemin_mnt)

