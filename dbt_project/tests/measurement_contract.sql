with biomedical_bounds as (
    select 'measurement domains' as rule
    from {{ ref('mart_cardiometabolic') }}
    where bmi <= 0 or waist <= 0 or systolic <= 0 or diastolic <= 0
       or hba1c <= 0 or hba1c > 100 or fasting_glucose <= 0
       or total_cholesterol <= 0 or hdl <= 0
       or fasting_hours not between 0 and 30 or fasting_hours != trunc(fasting_hours)
       or fasting_minutes not between 0 and 59 or fasting_minutes != trunc(fasting_minutes)
       or exam_session not in (0, 1)
       or body_measure_status not in (1, 2, 3, 4)
       or diabetes_response not in (1, 2, 3, 7, 9)
       or diabetes_insulin not in (1, 2, 7, 9)
       or diabetes_pills not in (1, 2, 7, 9)
       or bp_pairs not between 0 and 3
       or ((bp_pairs > 0) != (systolic is not null and diastolic is not null))
),
glucose_units as (
    select 'glucose unit consistency' as rule
    from {{ ref('stg_glu') }}
    where (fasting_glucose is null) != (fasting_glucose_mmol is null)
       -- Published values use three significant digits at higher magnitudes.
       or abs(fasting_glucose * 0.05551 - fasting_glucose_mmol)
          > case when fasting_glucose * 0.05551 < 10 then 0.005001 else 0.050001 end
),
total_cholesterol_units as (
    select 'total cholesterol unit consistency' as rule
    from {{ ref('stg_tchol') }}
    where (total_cholesterol is null) != (total_cholesterol_mmol is null)
       or abs(total_cholesterol * 0.02586 - total_cholesterol_mmol) > 0.005001
),
hdl_units as (
    select 'HDL cholesterol unit consistency' as rule
    from {{ ref('stg_hdl') }}
    where (hdl is null) != (hdl_mmol is null)
       or abs(hdl * 0.02586 - hdl_mmol) > 0.005001
)
select * from biomedical_bounds
union all select * from glucose_units
union all select * from total_cholesterol_units
union all select * from hdl_units
