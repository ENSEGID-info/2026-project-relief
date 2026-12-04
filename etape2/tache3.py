#Freia CHERIT*
#Extraction des données de tronçons de cours d’eau et carte des ordres de Strahler#

def tab_troncon(chemin_csv_ossau #OU# chemin_csv_haute_soule : pandas) -> pd.DataFrame
    """Generer un tableau par tronçon à partir du tableau sur les bassins
    
    parameters
    tab_donnees_bassins : pandas
        Tableau avec toutes les données, à extraire par tronçon 
        
    returns
    tab_troncon : pd.DataFrame
        Tableau par tronçon pour ordre_Strahler, longueur, pente
    """
pass
    
def carte_ordres_Strahler(tab_troncon: pandas, chemin_mnt : str) -> tt.GridObject :
    """Creer une carte avec les ordres de Strahler 
    
    parameters
    tab_troncon : pd.DataFrame
        Extraire données d'ordre de Strahler
    chemin_mnt : str
        Sert de support pour repasser les ordres de Strahler
        
    returns
    carte_ordres_Strahler : tt.Grid0bject
        Une carte colorée par tronçons selon l'ordre de Strahler
        
    """
pass
