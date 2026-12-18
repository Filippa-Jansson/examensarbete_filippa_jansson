#Checking if the Monte Carlo simulation agrees with the formula in dbt

import duckdb
import pytest

DB_PATH = "dnd_database.duckdb"
#Damage point per round
TOLERANCE = 0.1 

@pytest.fixture(scope="module")
def comparison():
    with duckdb.connect(DB_PATH, read_only = True) as con:
        return con.sql("""
            select
                f.class_name, f.level, f.armor_class, f.setup, f.weapon_name,
                f.main_hand_damage + f.off_hand_damage as formula_damage,
                f.crit_chance * (f.attacks + case when f.setup = 'Dual wield' then 1 else 0 end) as formula_crits,
                s.sim_damage_per_round,
                s.sim_crits_per_round
            from main_marts.fct_expected_damage f
            join simulation.sim_expected_damage s
                using (class_name, level, armor_class, is_raging, setup, weapon_name)
        """).df()

def test_every_combination_was_simulated(comparison):
    assert len(comparison) > 0

def test_damage_matches_formula(comparison):
    diff = (comparison.sim_damage_per_round - comparison.formula_damage).abs()
    worst = comparison.loc[diff.idxmax()]
    assert diff.max() < TOLERANCE, f"Largest difference {diff.max():.3f} for {worst.weapon_name}, level {worst.level}"

def test_crits_match_formula(comparison):
    diff = (comparison.sim_crits_per_round - comparison.formula_crits).abs()
    assert diff.max() < 0.01, f"Largest difference in crits per round: {diff.max():.4f}"
