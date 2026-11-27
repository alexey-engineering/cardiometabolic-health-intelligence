select
    d.seqn,
    d.age,
    d.sex,
    d.race,
    d.education,
    d.pir,
    d.pregnancy,
    d.strata,
    d.psu,
    d.interview_weight,
    d.mec_weight,
    coalesce(g.phlebotomy_weight, t.phlebotomy_weight, h.phlebotomy_weight) as phlebotomy_weight,
    l.fasting_weight,
    g.hba1c,
    l.fasting_glucose,
    f.fasting_hours,
    f.fasting_minutes,
    f.exam_session,
    q.diabetes_response,
    q.diabetes_insulin,
    q.diabetes_pills,
    x.bmi,
    x.waist,
    x.body_measure_status,
    b.systolic,
    b.diastolic,
    t.total_cholesterol,
    h.hdl,
    d.exam_status,
    cast(x.seqn is not null as integer) as bmx_present,
    cast(b.seqn is not null as integer) as bpxo_present,
    cast(g.seqn is not null as integer) as ghb_present,
    cast(l.seqn is not null as integer) as glu_present,
    cast(t.seqn is not null as integer) as tchol_present,
    cast(h.seqn is not null as integer) as hdl_present,
    cast(q.seqn is not null as integer) as diq_present,
    cast(f.seqn is not null as integer) as fastqx_present,
    coalesce(b.bp_pairs, 0) as bp_pairs,
    case when d.age < 20 then 'Under 20'
         when d.age < 40 then '20-39'
         when d.age < 60 then '40-59'
         else '60+' end as age_group
from {{ ref('stg_demo') }} as d
left join {{ ref('stg_bmx') }} as x using (seqn)
left join {{ ref('int_blood_pressure') }} as b using (seqn)
left join {{ ref('stg_ghb') }} as g using (seqn)
left join {{ ref('stg_glu') }} as l using (seqn)
left join {{ ref('stg_tchol') }} as t using (seqn)
left join {{ ref('stg_hdl') }} as h using (seqn)
left join {{ ref('stg_diq') }} as q using (seqn)
left join {{ ref('stg_fastqx') }} as f using (seqn)
