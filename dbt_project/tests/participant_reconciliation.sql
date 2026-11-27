with expected as (
    select
        (select count(*) from {{ ref('stg_demo') }}) as participants,
        (select count(*) from {{ ref('stg_bmx') }}) as bmx,
        (select count(*) from {{ ref('stg_bpxo') }}) as bpxo,
        (select count(*) from {{ ref('stg_ghb') }}) as ghb,
        (select count(*) from {{ ref('stg_glu') }}) as glu,
        (select count(*) from {{ ref('stg_tchol') }}) as tchol,
        (select count(*) from {{ ref('stg_hdl') }}) as hdl,
        (select count(*) from {{ ref('stg_diq') }}) as diq,
        (select count(*) from {{ ref('stg_fastqx') }}) as fastqx
),
observed as (
    select count(*) as participants,
           sum(bmx_present) as bmx,
           sum(bpxo_present) as bpxo,
           sum(ghb_present) as ghb,
           sum(glu_present) as glu,
           sum(tchol_present) as tchol,
           sum(hdl_present) as hdl,
           sum(diq_present) as diq,
           sum(fastqx_present) as fastqx
    from {{ ref('mart_cardiometabolic') }}
)
select * from expected
except
select * from observed
