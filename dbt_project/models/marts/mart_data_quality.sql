{% set variables = [
    ('DEMO_L', 'pir', 'poverty ratio', 'true', 'true', 'pir is not null'),
    ('DEMO_L', 'education', 'CDC code', 'age >= 20', 'true', 'education in (1, 2, 3, 4, 5)'),
    ('DEMO_L', 'pregnancy', 'CDC code', 'age between 20 and 44 and sex = 2 and exam_status = 2', 'true', 'pregnancy in (1, 2)'),
    ('BMX_L', 'bmi', 'kg/m²', 'age >= 2 and exam_status = 2', 'bmx_present = 1', 'bmi is not null'),
    ('BMX_L', 'waist', 'cm', 'age >= 2 and exam_status = 2', 'bmx_present = 1', 'waist is not null'),
    ('BPXO_L', 'systolic', 'mmHg', 'age >= 8 and exam_status = 2', 'bpxo_present = 1', 'systolic is not null'),
    ('BPXO_L', 'diastolic', 'mmHg', 'age >= 8 and exam_status = 2', 'bpxo_present = 1', 'diastolic is not null'),
    ('GHB_L', 'hba1c', '%', 'age >= 12 and exam_status = 2', 'ghb_present = 1', 'hba1c is not null'),
    ('GLU_L', 'fasting_glucose', 'mg/dL', 'age >= 12 and exam_status = 2', 'glu_present = 1', 'fasting_glucose is not null'),
    ('TCHOL_L', 'total_cholesterol', 'mg/dL', 'age >= 6 and exam_status = 2', 'tchol_present = 1', 'total_cholesterol is not null'),
    ('HDL_L', 'hdl', 'mg/dL', 'age >= 6 and exam_status = 2', 'hdl_present = 1', 'hdl is not null'),
    ('DIQ_L', 'diabetes_response', 'CDC code', 'age >= 1', 'diq_present = 1', 'diabetes_response in (1, 2, 3)'),
    ('FASTQX_L', 'fasting_hours', 'hours', 'age >= 1 and exam_status = 2', 'fastqx_present = 1', 'fasting_hours is not null'),
    ('FASTQX_L', 'fasting_minutes', 'minutes', 'age >= 1 and exam_status = 2', 'fastqx_present = 1', 'fasting_minutes is not null')
] %}
{% for component, variable, unit, eligible, present, observed in variables %}
select
    '{{ component }}' as component,
    '{{ variable }}' as variable,
    '{{ unit }}' as unit,
    count(*) as participant_count,
    count(*) filter (where {{ eligible }}) as age_exam_eligible_n,
    count(*) filter (where not ({{ eligible }})) as structurally_ineligible_n,
    count(*) filter (where {{ present }}) as component_present_n,
    count(*) filter (where ({{ eligible }}) and not ({{ present }})) as component_absent_among_eligible_n,
    count(*) filter (where ({{ eligible }}) and ({{ observed }})) as observed_among_eligible_n,
    count(*) filter (where ({{ eligible }}) and ({{ present }}) and not coalesce({{ observed }}, false))
        as missing_among_present_eligible_n,
    count(*) filter (where not ({{ eligible }}) and ({{ observed }})) as observed_outside_age_exam_eligibility_n,
    1 - observed_among_eligible_n::double / nullif(age_exam_eligible_n, 0) as missing_rate_among_eligible
from {{ ref('mart_cardiometabolic') }}
{% if not loop.last %} union all {% endif %}
{% endfor %}
