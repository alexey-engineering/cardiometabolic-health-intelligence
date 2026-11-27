select
    seqn,
    phafsthr as fasting_hours,
    phafstmn as fasting_minutes,
    phdsesnz as exam_session
from {{ source('cdc_xport', 'fastqx_l') }}
