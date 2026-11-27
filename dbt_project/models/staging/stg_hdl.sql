select
    seqn,
    wtph2yr as phlebotomy_weight,
    lbdhdd as hdl,
    lbdhddsi as hdl_mmol
from {{ source('cdc_xport', 'hdl_l') }}
