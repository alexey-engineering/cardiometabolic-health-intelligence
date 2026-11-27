select
    seqn,
    diq010 as diabetes_response,
    diq050 as diabetes_insulin,
    diq070 as diabetes_pills
from {{ source('cdc_xport', 'diq_l') }}
