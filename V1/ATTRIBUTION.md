# Attribution

## Career Ops module

The Career Ops capabilities in this project (profile setup, evaluate, triage,
tailor-resume, track, apply, research, outreach, compare) are adapted from the
MIT-licensed [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin)
by Andrew Shwetzer, itself adapted from `santifer/career-ops`.

The following reference documents in
[`backend/app/career_ops/prompts/`](backend/app/career_ops/prompts/) are ported
or adapted from that project:

- `scoring-rubric.md` - evaluation scoring rubric and persona modifiers
- `archetypes.md` - 15 industry archetypes and detection rules
- `profile-schema.md` - user profile field schema
- `states.md` - application state machine (mapped onto V1 Kanban stages)
- `ats-rules.md` - ATS-compliant resume rules

The original plugin runs as a set of Claude skills. In this project those
workflows are reimplemented as FastAPI endpoints backed by OpenRouter chat
completions, integrated with the existing job search engine and CRM.

career-ops-plugin is distributed under the MIT License. See the upstream
repository for the full license text.
