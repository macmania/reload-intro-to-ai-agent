import json
from typing import Optional

import os
import random
import time
from datetime import datetime
from typing import Annotated
import pandas as pd

from langgraph.config import get_stream_writer

import glob


def get_interval_df():
  # Get a list of all CSV files matching the pattern
  csv_files = glob.glob('data/interval_data/202*.csv')

  # Initialize an empty list to store dataframes
  dfs = []

  # Loop through the files and read them into dataframes
  for file in csv_files:
      df = pd.read_csv(file, sep=",")
      dfs.append(df)

  # Concatenate all dataframes into a single one
  combined_df = pd.concat(dfs, ignore_index=True)
  # Clean numeric fields (assuming these columns exist and need cleaning)
  combined_df["USAGE (kWh)"] = combined_df["USAGE (kWh)"].astype(str).str.replace(",", "").astype(float)
  combined_df["COST"] = combined_df["COST"].astype(str).str.replace("$", "").astype(float)
  combined_df["START DATETIME"] = pd.to_datetime(combined_df["DATE"] + ' ' + combined_df["START TIME"], format="%m/%d/%y %H:%M", errors='coerce')
  combined_df["END DATETIME"] = pd.to_datetime(combined_df["DATE"] + ' ' + combined_df["END TIME"], format="%m/%d/%y %H:%M", errors='coerce')
  
  writer = get_stream_writer()
  writer({"message": "Loading all interval data"})

  # Display the head of the combined dataframe
  return combined_df

def get_bill_df():
  df = pd.read_csv("data/billing_data/billing_data.csv", sep=",")
  df["START DATE"] = pd.to_datetime(df["START DATE"], format="%m/%d/%y", errors="coerce")
  df["END DATE"] = pd.to_datetime(df["END DATE"], format="%m/%d/%y", errors="coerce")
  df["USAGE (kWh)"] = df["USAGE (kWh)"].astype(str).str.replace(",", "").astype(float)
  df["COST"] = df["COST"].astype(str).str.replace("$", "").astype(float)
  return df

def get_usage_and_cost_from_kwh(start_date: datetime, end_date: datetime):
  """
  Load list of CSV  of electric billing data, return the total usage and cost
  between start_date and end_date (both datetime objects). This is the hour by hour
  usage cost. This is
  """
  # Read CSV
  df = get_interval_df()
  # Convert date columns

  # Keep only rows that overlap with the given range
  mask = (df["END DATETIME"] >= start_date) & (df["START DATETIME"] <= end_date)
  filtered = df.loc[mask]
  
  total_usage = filtered["USAGE (kWh)"].sum()
  total_cost = filtered["COST"].sum()
  
  writer = get_stream_writer()
  writer({"message": "Calculating usage and cost..."})

  return total_usage, total_cost
  
def get_bill_total(start_date: datetime, end_date: datetime):
  """
  retrieves the total bill cost, this is what the customer has paid
  """
  df = get_bill_df()
  mask = (df["END DATE"] >= start_date) & (df["END DATE"] <= end_date)
  filtered = df.loc[mask]
  writer = get_stream_writer()
  writer({"message": f"Getting bill total from {start_date_str} to {end_date_str}"})

  cost = filtered["COST"].sum()
  
  return float(cost)

def get_billing_summary():
  """
  gets total bill cost, this is what the customer has paid
  """
  df = get_bill_df()
  selected_columns = df[['START DATE', 'END DATE', 'USAGE (kWh)', 'COST']].copy()

  # Convert datetime columns to date only
  selected_columns['START DATE'] = selected_columns['START DATE'].dt.date
  selected_columns['END DATE'] = selected_columns['END DATE'].dt.date

  writer = get_stream_writer()
  writer({"message": f"Getting bill summary"})
  
  # Convert the selected columns to a list of lists (or you can choose a different format if preferred)
  summary = []
  for x in selected_columns.values.tolist():
    summary.append(f"Between the dates {x[0]} - {x[1]}, usage kwh was {x[2]} kWh total cost ${x[3]}")
  
  return summary