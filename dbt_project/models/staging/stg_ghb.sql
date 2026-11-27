select
    seqn,
    wtph2yr as phlebotomy_weight,
    lbxgh as hba1c
from {{ source('cdc_xport', 'ghb_l') }}
