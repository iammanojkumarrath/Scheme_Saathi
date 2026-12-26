# Supabase setup and security

1. Create a Supabase project and set `SUPABASE_URL`, `SUPABASE_ANON_KEY` or `SUPABASE_PUBLISHABLE_KEY`, plus server-only `SUPABASE_SERVICE_ROLE_KEY`.
2. Link the CLI with `supabase link --project-ref <your-project-ref>`, then apply `supabase/migrations/202612260001_initial_schema.sql` with `supabase db push`, or execute it in the Supabase SQL Editor.
3. The migration creates government reference tables, user data tables, indexes, the private `user-documents` bucket and RLS policies.
4. Public roles can select only published/verified schemes and portals, verified published vacancies, and active locations. User table policies require `auth.uid()` to match the row owner. Workflow child records are checked through their owning workflow. Import logs have no client grants.
5. Import with the server service role using `uv run python -m app.scripts.import_csv --directory ./data`.

Never expose the service-role key. Auth tokens are verified through Supabase Auth. Protected database clients attach the validated user's token so RLS sees the correct identity. Private document object paths are scoped to the user's UUID folder and are not returned by the document listing endpoint.

The migration was not applied in this workspace because no Supabase project credentials were provided. Run RLS integration tests against a separate test project before production deployment.
