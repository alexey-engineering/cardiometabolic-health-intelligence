select
    seqn,
    wtph2yr as phlebotomy_weight,
    lbxtc as total_cholesterol,
    lbdtcsi as total_cholesterol_mmol
from {{ source('cdc_xport', 'tchol_l') }}
