select
    seqn,
    ridageyr as age,
    riagendr as sex,
    ridreth3 as race,
    dmdeduc2 as education,
    indfmpir as pir,
    ridexprg as pregnancy,
    ridstatr as exam_status,
    sdmvstra as strata,
    sdmvpsu as psu,
    wtint2yr as interview_weight,
    wtmec2yr as mec_weight
from {{ source('cdc_xport', 'demo_l') }}
