{{ config(materialized='table') }}

with ranked as (
    select
        *,
        row_number() over (partition by role_family order by postings_mentioning desc, skill) as rank_in_role
    from {{ ref('stg_skill_demand') }}
    where role_family <> 'Other' and postings_mentioning > 0
)
select role_family, skill, postings_mentioning, total_postings, pct_of_postings, rank_in_role
from ranked
where rank_in_role <= 10
