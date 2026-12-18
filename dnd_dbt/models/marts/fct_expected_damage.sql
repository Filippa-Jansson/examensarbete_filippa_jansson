--expected damage for melee weapons
with weapons as (
    select * from {{ ref('dim_weapons')}}
    where weapon_range = 'Melee'
),

setups as (
    -- two handed weapons
    select weapon_name, 'Two-handed' as setup, avg_dice_damage as avg_dice, die_size, false as has_offhand
    from weapons where is_two_handed
    union all
    -- Versatile weapons, two handed
    select weapon_name, 'Versatile (two hands)', avg_dice_damage_2h, die_size_2h, false as has_offhand
    from weapons where is_versatile
    union all

    select weapon_name, 'Dual wield', avg_dice_damage, die_size, true
    from weapons where is_light
),

-- all weapon combonations x class/level x AC x rage on/off
combos as (
    select
        s.*,
        c.class_name, c.level, c.prof_bonus, c.attacks, c.ability_mod,
        c.has_reckless_attack, c.rage_damage_bonus, c.brutal_critical_dice,
        ac.armor_class,
        r.is_raging
    from setups s
    cross join {{ ref ('dim_class_levels') }} c
    cross join (select unnest(range(10, 21)) as armor_class) ac
    cross join (select unnest([true,false]) as is_raging) r
    where c.class_name in ('barbarian', 'fighter', 'ranger')
        --barbarian rage
        and (r.is_raging = false or c.class_name = 'barbarian')
),
-- hit chance calculation
chances as (
    select
        *,
        least(0.95, greatest(0.05, (21 - (armor_class - (ability_mod + prof_bonus))) / 20.0)) as hit_chance_base,
        case when is_raging then rage_damage_bonus else 0 end as rage_bonus
    from combos
),

per_attack as (
    select
        *,
        case when has_reckless_attack then 1 - power(1 - hit_chance_base, 2) else hit_chance_base end as hit_chance,
        case when has_reckless_attack then 1 - power(0.95, 2) else 0.05 end as crit_chance
    from chances
)

-- expected damage
select
    class_name || '-' || level as class_level_key,
    class_name,
    level,
    armor_class,
    is_raging,
    setup,
    weapon_name,
    attacks,
    round(hit_chance, 4) as hit_chance,
    round(crit_chance, 4) as crit_chance,

    -- main attack
    -- every attack = hit x (dices + modifier + rage) + crit x (extra dices + brutal critical)
    attacks * (
        hit_chance * (avg_dice + ability_mod + rage_bonus)
        + crit_chance * (avg_dice + brutal_critical_dice * (die_size + 1) /2.0)
    ) as main_hand_damage,
    -- second hand, 1 bonus action attack (no damage modifier)
    case when has_offhand then
        hit_chance * (avg_dice + rage_bonus) 
        + crit_chance * (avg_dice + brutal_critical_dice * (die_size + 1) /2.0)
    else 0 end as off_hand_damage,
    round(main_hand_damage + off_hand_damage, 1) as expected_damage_per_round,
    round(crit_chance * (attacks + case when has_offhand then 1 else 0 end), 2) as expected_crits_per_round
from per_attack
