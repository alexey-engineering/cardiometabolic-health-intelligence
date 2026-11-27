with readings as (
    select b.seqn, reading.systolic, reading.diastolic
    from {{ ref('stg_bpxo') }} as b
    cross join lateral (
        values (b.systolic_1, b.diastolic_1),
               (b.systolic_2, b.diastolic_2),
               (b.systolic_3, b.diastolic_3)
    ) as reading(systolic, diastolic)
)
select
    seqn,
    count(*) filter (where systolic is not null and diastolic is not null) as bp_pairs,
    avg(systolic) filter (where diastolic is not null) as systolic,
    avg(diastolic) filter (where systolic is not null) as diastolic
from readings
group by seqn
