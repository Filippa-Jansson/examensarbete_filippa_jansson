"The Monte Carlo simulation"

"""It will roll the dice by round to check that the formula 
in fct_expected_damage gives the right expected damage """

import duckdb
import numpy as np
import pandas as pd

DB_PATH = "dnd_database.duckdb"
N_ROUNDS = 100_000
LEVELS = [1, 5, 10]
ARMOR_CLASSES = [12, 15, 18]
SEED = 42

rng = np.random.default_rng(SEED)

def roll(num_dice, die_size, n):
    "Rolls num_dice dice with the die_size sides amount of times in N_ROUNDS, then returns the sum per roll"
    return rng.integers(1, die_size + 1, size=(n, num_dice)).sum(axis=1)

def simulate_attack(c, n, is_main_hand):
    "Simulate N_ROUNDS attacks, then returns (damage,crits) per attack"
    d20 = rng.integers(1, 21, size=n)
    #Reckless Attack: Rolls twice with advantage, keeps the best roll
    if c.has_reckless_attack:
        d20 = np.maximum(d20, rng.integers(1, 21, size=n))

    #Natural 20 always hits and crits
    crit = d20 == 20
    hit = crit | ((d20 != 1) & (d20 + c.ability_mod + c.prof_bonus >= c.armor_class))

    damage = roll(c.num_dice, c.die_size, n) + c.rage_bonus
    #Off hand adds no ability
    if is_main_hand:
        damage = damage + c.ability_mod
    #When a crit is hit, roll the dice again
    extra_on_crit = roll(c.num_dice, c.die_size, n)
    #Brutal Critical: one more weapon die
    if c.brutal_critical_dice > 0:
        extra_on_crit = extra_on_crit + roll(c.brutal_critical_dice, c.die_size, n)
    damage = damage + np.where(crit, extra_on_crit, 0)

    return np.where(hit,damage, 0), crit

def simulate_round(c, n):
    "Simulate N rounds for one combination, returns total damage and crits per round"
    total_damage = np.zeros(n, dtype=np.int64)
    total_crits = np.zeros(n, dtype=np.int64)
    for _ in range(c.attacks):
        damage, crits = simulate_attack(c, n, is_main_hand=True)
        total_damage += damage
        total_crits += crits
    #Dual wield: one bonus action attack
    if c.has_offhand:
        damage, crits = simulate_attack(c, n, is_main_hand=False)
        total_damage += damage
        total_crits += crits
    return total_damage, total_crits

def load_combinations(con):
    "Reads the combinations to simulate from the dbt marts"
    return con.sql(f"""
        select
            f.class_name, f.level, f.armor_class, f.is_raging, f.setup, f.weapon_name,
            f.attacks,
            c.prof_bonus, c.ability_mod, c.has_reckless_attack, c.brutal_critical_dice,
            case when f.is_raging then c.rage_damage_bonus else 0 end as rage_bonus,
            w.num_dice,
            case when f.setup = 'Versatile (two hands)' then w.die_size_2h else w.die_size end as die_size,
            f.setup = 'Dual wield' as has_offhand
        from main_marts.fct_expected_damage f
        join main_marts.dim_class_levels c using (class_name, level)
        join main_marts.dim_weapons w using (weapon_name)
        where f.level in {tuple(LEVELS)} and f.armor_class in {tuple(ARMOR_CLASSES)}
    """).df()
    
def main():
    with duckdb.connect(DB_PATH) as con:
        combos = load_combinations(con)
        print(f"Simulating {len(combos)} combinations x {N_ROUNDS:,} rounds...")

        results, distribution = [], []
        for c in combos.itertuples(index=False):
            damage, crits = simulate_round(c, N_ROUNDS)
            keys = dict(class_name=c.class_name, level=c.level, armor_class =c.armor_class,
                        is_raging=c.is_raging, setup=c.setup, weapon_name=c.weapon_name)
            results.append({**keys,
                            "sim_damage_per_round": damage.mean(),
                            "sim_crits_per_round": crits.mean(),
                            "n_rounds": N_ROUNDS})
            values, counts = np.unique(damage, return_counts=True)
            distribution += [{**keys, "damage": int(v), "rounds": int(k)} for v, k in zip(values, counts)]

        sim_results = pd.DataFrame(results)
        sim_distribution = pd.DataFrame(distribution)
        con.execute("create schema if not exists simulation")
        con.execute("create or replace table simulation.sim_expected_damage as select * from sim_results")
        con.execute("create or replace table simulation.sim_damage_distribution as select * from sim_distribution")
        print(f"Saved {len(sim_results)} results and {len(sim_distribution)} distribution rows.")

if __name__ == "__main__":
    main()
