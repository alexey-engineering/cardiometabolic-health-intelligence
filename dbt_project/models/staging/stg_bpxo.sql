select
    seqn,
    bpxosy1 as systolic_1,
    bpxodi1 as diastolic_1,
    bpxosy2 as systolic_2,
    bpxodi2 as diastolic_2,
    bpxosy3 as systolic_3,
    bpxodi3 as diastolic_3
from {{ source('cdc_xport', 'bpxo_l') }}
