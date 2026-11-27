select
    seqn,
    bmdstats as body_measure_status,
    bmxbmi as bmi,
    bmxwaist as waist
from {{ source('cdc_xport', 'bmx_l') }}
