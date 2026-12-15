with source as( select * from {{ source('raw', 'equipment') }} 
),

weapons as ( 
    select
        name,
        weapon_category,
        weapon_range,
        damage ->> 'damage_dice' as damage_dice,
        damage -> 'damage_type' ->> 'name' as damage_type,
        "2h_damage" ->> 'damage_dice' as "damage_dice_2h",
        json_extract_string(properties, '$[*].name') as property_names
    from source
    where equipment_category ->> 'name' = 'Weapon'
        and damage is not null
),

fixed as (
    select
        * replace (
            case
                when name = 'Crossbow, heavy'
                then list_transform(property_names, lambda p: case when p = 'Light' then 'Heavy' else p end)
                else property_names
                end as property_names
        )
    from weapons
)

select
    name,
    weapon_category,
    weapon_range,
    damage_type,
    damage_dice,
    cast(split_part(damage_dice, 'd', 1) as integer) as num_dice,
    cast(split_part(damage_dice, 'd', 2) as integer) as die_size,
    cast(split_part(damage_dice_2h, 'd', 2) as integer) as dice_size_2h,
    property_names,
    list_contains(property_names, 'Light') as is_light,
    list_contains(property_names, 'Heavy') as is_heavy,
    list_contains(property_names, 'Two-Handed') as is_two_handed,
    list_contains(property_names, 'Versatile') as is_versatile
from fixed