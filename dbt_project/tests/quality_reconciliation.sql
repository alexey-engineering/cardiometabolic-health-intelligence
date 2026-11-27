select component, variable
from {{ ref('mart_data_quality') }}
where participant_count != age_exam_eligible_n + structurally_ineligible_n
   or age_exam_eligible_n != component_absent_among_eligible_n + observed_among_eligible_n
       + missing_among_present_eligible_n
   or missing_rate_among_eligible not between 0 and 1
