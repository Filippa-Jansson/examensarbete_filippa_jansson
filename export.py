#Exporting the dbt marts and the simulation to csv filer for power bi

from pathlib import Path
import duckdb

DB_PATH = "dnd_database.duckdb"
OUT_DIR = Path("dnd_data/powerbi")

TABLES = {
    "dim_weapons": "select * from main_marts.dim_weapons",
    "dim_class_levels": "select * from main_marts.dim_class_levels",
    "fct_expected_damage": "select * from main_marts.fct_expected_damage",
    "sim_expected_damage": "select class_name || '-' || level as class_level_key, * from simulation.sim_expected_damage",
    "sim_damage_distribution": "select class_name || '-' || level as class_level_key, * from simulation.sim_damage_distribution",
}

def main():
    OUT_DIR.mkdir(parents = True, exist_ok = True)
    with duckdb.connect(DB_PATH, read_only=True) as con:
        for name, query in TABLES.items():
            path = OUT_DIR / f"{name}.csv"
            con.sql(query).write_csv(str(path))
            rows = con.sql(f"select count(*) from ({query})").fetchall()[0][0]
            print(f"{name}: {rows} rows -> {path}")

if __name__ == "__main__":
    main()