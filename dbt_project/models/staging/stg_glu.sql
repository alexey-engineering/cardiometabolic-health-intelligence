select
    seqn,
    wtsaf2yr as fasting_weight,
    lbxglu as fasting_glucose,
    lbdglusi as fasting_glucose_mmol
from {{ source('cdc_xport', 'glu_l') }}
