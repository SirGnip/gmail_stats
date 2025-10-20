"""
Read the dataframe written by `email_to_df.py` and do processing on it
"""
import pandas as pd

DF_PATH = 'dataframe.SAVE.pickle'

pd.set_option('display.max_rows', 500)
pd.set_option('display.max_columns', 500)
pd.set_option('display.width', 300)

df = pd.read_pickle(DF_PATH)
print(df.shape)