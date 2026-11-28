import pandas as pd
import pyarrow.parquet as pq
import numpy as np
import sqlite3
import os

table_filepath = './KCD3/Tables/'
db_filepath = './KCD3/KCD3item.db'

connectobj = sqlite3.connect(db_filepath)
cursorobj = connectobj.cursor()

bodypart          = pd.read_sql("SELECT * FROM BodyPart", con = connectobj)
category          = pd.read_sql("SELECT * FROM Category", con = connectobj)
categorycoverage  = pd.read_sql("SELECT * FROM CategoryCoverage", con = connectobj)
colour            = pd.read_sql("SELECT * FROM Colour", con = connectobj)
designtier        = pd.read_sql("SELECT * FROM DesignTier", con = connectobj)
item              = pd.read_sql("SELECT * FROM Item", con = connectobj)
layer             = pd.read_sql("SELECT * FROM Layer", con = connectobj)
material          = pd.read_sql("SELECT * FROM Material", con = connectobj)
materialcolour    = pd.read_sql("SELECT * FROM MaterialColour", con = connectobj)
materialthickness = pd.read_sql("SELECT * FROM MaterialThickness", con = connectobj)
parentitem        = pd.read_sql("SELECT * FROM ParentItem", con = connectobj)
quality           = pd.read_sql("SELECT * FROM Quality", con = connectobj)
rarity            = pd.read_sql("SELECT * FROM Rarity", con = connectobj)
style             = pd.read_sql("SELECT * FROM Style", con = connectobj)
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
    df['areaM2']           ** weights[weights['parameter'] == 'm_area']   ['value'].item() * 
    df['arealDensityKgM2'] ** weights[weights['parameter'] == 'm_density']['value'].item() * 
    df['massFactor_quality']       ** weights[weights['parameter'] == 'm_quality']['value'].item() * 
    df['massFactor']  ** weights[weights['parameter'] == 'm_tier']   ['value'].item()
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

df.to_csv('./KCD3/Tables/itemuid.csv')

# 7. Final Selection
itemUID = df[['itemUid', 'itemId', 'thicknessId', 'qualityId', 'colourId',
                'price', 'durability', 'massKg', 'stabDef', 'slashDef', 'bludgeonDef']]
itemUID.to_parquet('./KCD3/itemUID.parquet', engine='pyarrow')


