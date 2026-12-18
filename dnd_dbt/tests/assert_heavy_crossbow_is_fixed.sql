-- Crossbow, Heavy: it had value 'Light' in the raw data

select *
from {{ ref ('dim_weapons') }}
where weapon_name = 'Crossbow, heavy'
    and (is_light or not is_heavy)