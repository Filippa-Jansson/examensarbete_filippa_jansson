import ast
import json
import duckdb
import pandas as pd

# Load the data into a DuckDB database
con = duckdb.connect("dnd_database.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS raw")

# Load the csv file data and remove the unnamed columns
equipment = pd.read_csv("dnd_data/equipment.csv").drop(columns=["Unnamed: 0"])

# Convert the columns to JSON format
def to_json(text):
    if pd.isna(text):
        return None
    return json.dumps(ast.literal_eval(text))

for col in ["equipment_category", "damage", "properties", "2h_damage", "range"]:
    equipment[col] = equipment[col].apply(to_json)

# Create a table in the DuckDB database and insert the data
con.execute("CREATE OR REPLACE TABLE raw.equipment AS SELECT * FROM equipment")
print("raw.equipment:", con.execute("SELECT count(*) FROM raw.equipment").fetchone()[0], "rows")

# Loads the level data(json) into the DuckDB database
con.execute("""
    CREATE OR REPLACE TABLE raw.class_levels AS 
    SELECT * FROM read_json_auto('dnd_data/raw/levels_*.json')
""")
print("raw.class_levels:")
print(con.execute("""
    SELECT class.name AS class_name, count(*) AS levels 
    FROM raw.class_levels 
    GROUP BY class_name
""").fetchall())