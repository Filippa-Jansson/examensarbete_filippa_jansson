with source as (
    select * from {{ source('raw','class_levels')}}
),

levels as (
    select
        lower(class.name) as class_name,
        level,
        prof_bonus,
        list_transform(features, lambda f: f.name) as new_features,
        coalesce(class_specific.rage_damage_bonus, 0) as rage_damage_bonus,
        coalesce(class_specific.brutal_critical_dice, 0) as brutal_critical_dice
    from source
),

cumulative as (
    select
        *,
        flatten(list(new_features) over (
            partition by class_name order by level
            rows between unbounded preceding and current row
        )) as all_features
    from levels
)

select
    class_name,
    level,
    prof_bonus,
    rage_damage_bonus,
    brutal_critical_dice,
    1 + len(list_filter(all_features, lambda f: f like 'Extra Attack%')) as attacks,
    list_contains(all_features, 'Reckless Attack') as has_reckless_attack,
    new_features
from cumulative