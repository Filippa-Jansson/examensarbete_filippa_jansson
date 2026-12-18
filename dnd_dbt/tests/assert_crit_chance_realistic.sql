-- A crit is a natural 20, so 5% chance without advantage, 9,75% with advantage
-- This test will fail if another row has an another crit chance

select *
from {{ ref ('fct_expected_damage') }}
where crit_chance not in (0.05, 0.0975)