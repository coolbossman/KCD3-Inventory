import pandas as pd
import pyarrow.parquet as pq
import numpy as np
import sqlite3
import os
from itertools import chain

db_filepath = './db/KCD3item.db'

connectobj = sqlite3.connect(db_filepath)
cursorobj = connectobj.cursor()

def read_table(table_name):
    
    table_names = pd.read_sql("SELECT name FROM sqlite_master WHERE type = 'table'", con = connectobj)
    
    if table_name not in table_names:
        print("Not a valid table\nThe list of valid tables is:")
        print(*table_names, sep =', ')
    
    table = pd.read_sql(f"SELECT * FROM {table_name}", con = connectobj)
    
    return table

def find_item(item_name):
    '''
    Reads item name and returns the names and item ids as a string
    '''
    
    # 1. Check and return parent id from name
    parent_id_query = "SELECT parentItemId FROM ParentItem WHERE name LIKE '%' || ? || '%'"
    cursorobj.execute(parent_id_query, (item_name,))
    parent_id = cursorobj.fetchall()
    
    # 2. If nothing found, check if sub item name exists
    if not parent_id:
        item_id_query = "SELECT itemId FROM Item WHERE name LIKE '%' || ? || '%'"
        cursorobj.execute(item_id_query, (item_name,))
        item_id = cursorobj.fetchall()
    
    # 3. If still nothing found, raise error
        if not item_id:
            raise ValueError("No items or parent items found, check your spelling!")
        
    # 4. If only sub item exists, return it and parent item
        else:
            item_id = list(chain(*item_id))
            parent_id_query = "SELECT parentItemId FROM Item WHERE itemId IN ({0})".format(', '.join('?' for _ in item_id))
            cursorobj.execute(parent_id_query, item_id)
            parent_ids = cursorobj.fetchall()
            parent_ids = list(chain(*parent_ids))
            parent_name_query = "SELECT name FROM ParentItem WHERE parentItemId IN ({0})".format(', '.join('?' for _ in parent_ids))
            cursorobj.execute(parent_name_query, parent_ids)
            parent_names = cursorobj.fetchall()
            
            return f'ParentItem(s)-Item:{list(chain(*parent_names))}-{item_name}; ParentId(s):{parent_ids}; ItemId:{item_id}'
    
    # 5. If one parent item found, return it and sub items
    elif len(parent_id) == 1:
        parent_id_query = "SELECT parentItemId FROM Item WHERE itemId IN ({0})".format(', '.join('?' for _ in item_id))
        cursorobj.execute(parent_id_query, item_id)
        parent_ids = cursorobj.fetchall()
        parent_ids = list(chain(*parent_ids))
        parent_name_query = "SELECT name FROM ParentItem WHERE parentItemId IN ({0})".format(', '.join('?' for _ in parent_ids))
        cursorobj.execute(parent_name_query, parent_ids)
        parent_names = cursorobj.fetchall()
        
        return f'ParentItem(s)-Item:{list(chain(*parent_names))}-{item_name}; ParentId(s):{parent_ids}; ItemId:{item_id}'
    
    # 6. If mulitple parent items found, return them
    else:
        parent_ids = list(chain(*parent_id))
        parent_names_query = "SELECT name FROM ParentItem WHERE parentItemId IN ({0})".format(', '.join('?' for _ in parent_ids))
        cursorobj.execute(parent_names_query, parent_ids)
        parent_names = cursorobj.fetchall()
        
        return f'ParentItems:{list(chain(*parent_names))}; ParentIds:{parent_ids}'

def read_item(item_id):
    '''
    Reads an item id and returns placement information about them as a dict
    '''
    
    item_info = {}
    
    # 1. Reference ids
    
    category_id_query = 'SELECT categoryId FROM Item WHERE itemId == ?'
    cursorobj.execute(category_id_query, (item_id,))
    category_id    = cursorobj.fetchone()
    
    material_id_query = 'SELECT materialId FROM Item WHERE itemId == ?'
    cursorobj.execute(material_id_query, (item_id,))
    material_id    = cursorobj.fetchone()
    
    coverage_id_query = 'SELECT coverageId FROM Item WHERE itemId == ?'
    cursorobj.execute(coverage_id_query, (item_id,))
    coverage_id    = cursorobj.fetchone()
    
    tier_id_query = 'SELECT tierId FROM Item WHERE itemId == ?'
    cursorobj.execute(tier_id_query, (item_id,))
    tier_id        = cursorobj.fetchone()
    
    # 2. Ids from reference ids
    category_name_query = 'SELECT name FROM Category WHERE categoryId == ?'
    cursorobj.execute(category_name_query, category_id)
    category_name  = cursorobj.fetchone()
    
    coverage_name_query = 'SELECT coverageName FROM ItemCoverage WHERE coverageId == ?'
    cursorobj.execute(coverage_name_query, coverage_id)
    coverage_name  = cursorobj.fetchone()
    
    # 3. Secondary References
    covered_part_ids_query = 'SELECT bodyPartId FROM ItemCoverage WHERE coverageId == ?'
    cursorobj.execute(covered_part_ids_query, coverage_id)
    covered_part_ids  = cursorobj.fetchall()
    covered_part_ids = list(chain(*covered_part_ids))
    
    colour_ids_query = 'SELECT colourId FROM MaterialColour WHERE materialId == ?'
    cursorobj.execute(colour_ids_query, material_id)
    colour_ids     = cursorobj.fetchall()
    
    material_name_query = 'SELECT name FROM Material WHERE materialId == ?'
    cursorobj.execute(material_name_query, material_id)
    material_name  = cursorobj.fetchone()
    
    tier_name_query = 'SELECT name FROM DesignTier WHERE tierId == ?'
    cursorobj.execute(tier_name_query, tier_id)
    tier_name      = cursorobj.fetchone()
    
    # 4. Tertiary References
    colour_ids = list(chain(*colour_ids))
    colour_names_query = 'SELECT name FROM Colour WHERE colourId IN ({0})'.format(', '.join('?' for _ in colour_ids))
    cursorobj.execute(colour_names_query, colour_ids)
    colour_names   = cursorobj.fetchall()
    colour_names = list(map(lambda x: ''.join(x), colour_names))
    
    # 5. Immediate ids
    canCoA_query = 'SELECT canCoatOfArms FROM Item WHERE itemId == ?'
    cursorobj.execute(canCoA_query, (item_id,))
    canCoA      = cursorobj.fetchone()
    
    canAventail_query = 'SELECT canAventail FROM Item WHERE itemId == ?'
    cursorobj.execute(canAventail_query, (item_id,))
    canAventail      = cursorobj.fetchone()
    
    item_info.update({'Category': category_name[0], 'CanCoA': canCoA[0], 'CanAven': canAventail[0], 'Coverage': coverage_name[0], 'Tier': tier_name[0], 'Material': material_name[0], 'AvailableColours': colour_names, 'CoveredPartIds': covered_part_ids})

    return item_info

def add_item(item_stats):
    return 0

def recreate_stats_table():
    
    # 0. Read tables from db into dfs
    # bodypart          = pd.read_sql("SELECT * FROM BodyPart", con = connectobj)
    category          = pd.read_sql("SELECT * FROM Category", con = connectobj)
    # categorycoverage  = pd.read_sql("SELECT * FROM CategoryCoverage", con = connectobj)
    colour            = pd.read_sql("SELECT * FROM Colour", con = connectobj)
    designtier        = pd.read_sql("SELECT * FROM DesignTier", con = connectobj)
    item              = pd.read_sql("SELECT * FROM Item", con = connectobj)
    # layer             = pd.read_sql("SELECT * FROM Layer", con = connectobj)
    material          = pd.read_sql("SELECT * FROM Material", con = connectobj)
    materialcolour    = pd.read_sql("SELECT * FROM MaterialColour", con = connectobj)
    materialthickness = pd.read_sql("SELECT * FROM MaterialThickness", con = connectobj)
    parentitem        = pd.read_sql("SELECT * FROM ParentItem", con = connectobj)
    quality           = pd.read_sql("SELECT * FROM Quality", con = connectobj)
    # rarity            = pd.read_sql("SELECT * FROM Rarity", con = connectobj)
    # style             = pd.read_sql("SELECT * FROM Style", con = connectobj)
    thickness         = pd.read_sql("SELECT * FROM Thickness", con = connectobj)
    weights           = pd.read_sql("SELECT * FROM Weights", con = connectobj)

    # 1. Prepare base data by merging names into the item table
    df = item.merge(category, on='categoryId', how='left', suffixes=('', '_item'))
    df = df.merge(designtier, on='tierId', how='left', suffixes=('', '_tier'))
    df = df.merge(parentitem, on='parentItemId', how='left', suffixes=('', '_parent'))
    df['name_parent'] = df['name_parent'].fillna('')

    # 2. Bring in the material-specific attributes
    df = df.merge(materialcolour, on='materialId', how='inner')
    df = df.merge(materialthickness, on='materialId', how='inner')

    # 3. Bring in the Quality table (Cross Join)
    df['key'] = 0
    quality['key'] = 0
    df = df.merge(quality, on='key', how='inner', suffixes=('', '_quality'))

    # 4. Bring in the final lookup tables for names
    df = df.merge(colour, on='colourId', how='left', suffixes=('', '_colour'))
    df = df.merge(thickness, on='thicknessId', how='left', suffixes=('', '_thickness'))
    df = df.merge(material, on='materialId', how='left', suffixes=('', '_material'))

    # 5. Generate the UID using vectorized string addition
    df['itemUid'] = (
        df['name'] + 
        df['name_parent'] + 
        df['name_quality'] + 
        df['name_thickness'] + 
        df['name_colour']
    ).str.replace(" ", "", regex=False)

    # 6. Calculate Stats
    df['massKg'] = (
        df['areaM2']                ** weights[weights['parameter'] == 'm_area']   ['value'].item() * 
        df['arealDensityKgM2']      ** weights[weights['parameter'] == 'm_density']['value'].item() * 
        df['massFactor_quality']    ** weights[weights['parameter'] == 'm_quality']['value'].item() * 
        df['massFactor']            ** weights[weights['parameter'] == 'm_tier']   ['value'].item()
    )

    df['price'] = ( # ( wM × weight × price_per_kg + wL × area × labour_per_m2 × T^wTl ) × (material price step ^ (quality − 4))^wQ × tierPrice^wT
        (weights[weights['parameter'] == 'pr_mat']['value'].item() * df['massKg'] * df['pricePerKg'] + 
        weights[weights['parameter'] == 'pr_lab']['value'].item() * df['areaM2'] * df['labourPerM2'] *
        df['thicknessFactor']   ** weights[weights['parameter'] == 'pr_lab_thk']['value'].item()) * 
        (df['priceQualityStep'] ** (df['qualityId'] - 4)) ** weights[weights['parameter'] == 'pr_quality']['value'].item() *
        df['priceFactor'] ** weights[weights['parameter'] == 'pr_tier']['value'].item()
    )

    df['durability'] = ( # base_durability × T^wTd × Qdur^wQ × tierDur^wT × (area / ref_area)^wA
        df['baseDurability'] *
        df['thicknessFactor'] ** weights[weights['parameter'] == 'du_thk']['value'].item() *
        df['durabilityFactor_quality'] ** weights[weights['parameter'] == 'du_quality']['value'].item() *
        df['durabilityFactor'] ** weights[weights['parameter'] == 'du_tier']['value'].item() *
        (df['areaM2'] / df['refAreaM2']) ** weights[weights['parameter'] == 'du_area']['value'].item()
    )

    df['stabDef'] = ( # base_def_d × T^wTd(d) × Qdef^wQ × tierDef^wT × (area / ref_area)^wA     (d = stab, slash, bludgeon; separate thickness weight per type)
        df['defStab'] *
        df['thicknessFactor'] ** weights[weights['parameter'] == 'de_thk_stab']['value'].item() *
        df['defenceFactor_quality'] ** weights[weights['parameter'] == 'de_quality']['value'].item() *
        df['defenceFactor'] ** weights[weights['parameter'] == 'de_tier']['value'].item() *
        (df['areaM2'] / df['refAreaM2']) ** weights[weights['parameter'] == 'de_area']['value'].item()
    )

    df['slashDef'] = ( # base_def_d × T^wTd(d) × Qdef^wQ × tierDef^wT × (area / ref_area)^wA
        df['defSlash'] *
        df['thicknessFactor'] ** weights[weights['parameter'] == 'de_thk_slash']['value'].item() *
        df['defenceFactor_quality'] ** weights[weights['parameter'] == 'de_quality']['value'].item() *
        df['defenceFactor'] ** weights[weights['parameter'] == 'de_tier']['value'].item() *
        (df['areaM2'] / df['refAreaM2']) ** weights[weights['parameter'] == 'de_area']['value'].item()
    )

    df['bludgeonDef'] = ( # base_def_d × T^wTd(d) × Qdef^wQ × tierDef^wT × (area / ref_area)^wA
        df['defBludgeon'] *
        df['thicknessFactor'] ** weights[weights['parameter'] == 'de_thk_blud']['value'].item() *
        df['defenceFactor_quality'] ** weights[weights['parameter'] == 'de_quality']['value'].item() *
        df['defenceFactor'] ** weights[weights['parameter'] == 'de_tier']['value'].item() *
        (df['areaM2'] / df['refAreaM2']) ** weights[weights['parameter'] == 'de_area']['value'].item()
    )


    # 7. Final Selection
    itemUID = df[['itemUid', 'itemId', 'thicknessId', 'qualityId', 'colourId',
                'price', 'durability', 'massKg', 'stabDef', 'slashDef', 'bludgeonDef']]


    stats_path = os.path.join(os.path.dirname(__file__), 'db', 'itemUID.parquet')
    itemUID.to_parquet(stats_path, engine='pyarrow')


