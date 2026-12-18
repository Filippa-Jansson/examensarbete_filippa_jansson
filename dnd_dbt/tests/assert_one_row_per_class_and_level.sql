select class_name, level, count(*) as rows_per_level
from {{ ref('dim_class_levels') }}
group by class_name, level
having count(*) > 1