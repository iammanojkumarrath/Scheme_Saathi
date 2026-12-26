# CSV schemas

All files are UTF-8 CSV with a header row. Required columns are validated by `app.scripts.import_csv`; extra columns are retained for compatibility.

* `portal_sources.csv`: `portal_id,category,government_level,state,portal_name,official_url,main_use,jansathi_use,portal_role,notes,source_verification_status,last_verified_at,published`. Existing source columns (`Category`, `Government_Level`, `Portal_Name`, `Official_URL`, `Main_Use`, `JanSathi_Use`, `Portal_Role`, `Notes`) are accepted and preserved.
* `schemes.csv`: scheme identity, category, government level/state/district, department, description, benefits, beneficiaries, summary, structured age/income/occupation/education/land/rural-urban attributes, official/source/application URLs, method/status/effective dates, verification fields, language, and search tags. The exact columns are in the CSV header.
* `eligibility_rules.csv`: `rule_id,scheme_id,field_name,operator,expected_value,unit,is_required,rule_description,source_url,effective_from,effective_to`. Operators: `equals,not_equals,greater_than,greater_than_or_equal,less_than,less_than_or_equal,between,in,contains,boolean`. Use `|` for the two `between` bounds and for `in` alternatives.
* `scheme_documents.csv`: `document_id,scheme_id,document_name,is_mandatory,document_description,accepted_format,official_reference_url`.
* `application_steps.csv`: `step_id,scheme_id,step_number,step_title,instructions,official_portal_url,action_type,requires_user_confirmation`.
* `job_opportunities.csv`: `opportunity_id,title,organization,category,opportunity_type,location,qualification,required_skills,application_start,application_deadline,official_url,source_url,last_verified_at,status`.
* `locations.csv`: `state,district,optional_region_type,status,source_url,last_verified_at`.

Scheme IDs are stable text identifiers chosen by maintainers. Foreign keys from rules, documents, and steps must refer to a scheme row in `schemes.csv`.
