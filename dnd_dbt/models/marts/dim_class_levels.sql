select
    class_name,
    level,
    prof_bonus,
    attacks,
    has_reckless_attack,
    rage_damage_bonus,
    brutal_critical_dice,
    case when level >= 8 then 5 when level >= 4 then 4 else 3 end as ability_mod,
    class_name || '-' || level as class_level_key
from {{ ref('stg_class_levels')}}