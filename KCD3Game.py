import pandas as pd
import numpy as np
import pyarrow.parquet as pq
import os
from readDB import *




    
def main():
    x = 1
    while x:
        item_name = str(input("Item Name:"))
        print(find_item(item_name))
        item_id = int(input("Item Id:"))
        print(read_item(item_id))
    itemTablePath = './db/itemUID.parquet'
    
    current_items = np.zeros(shape=(4,6))
    # print(current_items)

main()

