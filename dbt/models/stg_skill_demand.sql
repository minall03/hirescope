select
    role_family,
    skill,
    postings_mentioning::int as postings_mentioning,
    total_postings::int as total_postings,
    round(100.0 * postings_mentioning / nullif(total_postings, 0), 1) as pct_of_postings
from {{ source('raw', 'gold_skill_demand') }}
