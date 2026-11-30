import pandas as pd
import numpy as np
import pyarrow.parquet as pq
import os
from readDB import *



def read_items(tablepath, category, item):
    
    items = pd.read_parquet(tablepath, engine='pyarrow')
    
    item_id = 
    
def main():
    
    itemTablePath = './db/itemUID.parquet'
    
    current_items = np.zeros(shape=(4,6))
    print(current_items)

main()

