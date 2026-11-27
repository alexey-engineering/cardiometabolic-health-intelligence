with participants as (
    select * from {{ ref('mart_cardiometabolic') }}
),
design_errors as (
    select 'design fields' as rule
    from participants
    where age is null or age < 0 or age > 80 or age != trunc(age)
       or sex is null or sex not in (1, 2)
       or race is null or race not in (1, 2, 3, 4, 6, 7)
       or education not in (1, 2, 3, 4, 5, 7, 9)
       or pregnancy not in (1, 2, 3)
       or pir < 0 or pir > 5
       or exam_status is null or exam_status not in (1, 2)
       or strata is null or strata <= 0 or strata != trunc(strata)
       or psu is null or psu not in (1, 2)
       or interview_weight is null or interview_weight <= 0
       or mec_weight is null or mec_weight < 0
       or (exam_status = 2) != (mec_weight > 0)
       or phlebotomy_weight < 0 or (phlebotomy_weight > 0 and exam_status != 2)
       or fasting_weight < 0 or (fasting_weight > 0 and exam_status != 2)
),
stratum_errors as (
    select 'masked design coverage' as rule
    from participants
    group by strata
    having count(distinct psu) != 2
),
fasting_errors as (
    select 'positive fasting weight eligibility' as rule
    from participants
    where fasting_weight > 0 and (
        fasting_glucose is null or age < 12
        or exam_session is distinct from 0
        or not coalesce(fasting_hours between 8 and 23 and fasting_minutes between 0 and 59, false)
    )
),
phlebotomy_alignment_errors as (
    select 'phlebotomy weight alignment' as rule
    from {{ ref('stg_tchol') }} as t
    full join {{ ref('stg_hdl') }} as h using (seqn)
    full join {{ ref('stg_ghb') }} as g using (seqn)
    where t.seqn is null or h.seqn is null
       or t.phlebotomy_weight is null or t.phlebotomy_weight != h.phlebotomy_weight
       or h.phlebotomy_weight is null
       or (g.seqn is not null and g.phlebotomy_weight is distinct from t.phlebotomy_weight)
)
select * from design_errors
union all select * from stratum_errors
union all select * from fasting_errors
union all select * from phlebotomy_alignment_errors
