# Profile Schema Reference

This documents every field in the user profile. The structured profile is stored
as JSON in the `user_profiles.structured` column.

## Fields

```yaml
# === Identity ===
name: "Your Name"
email: "your@email.com"            # Optional. Used in resume header.
phone: ""                          # Optional. Used in resume header.
linkedin_url: ""                   # Optional. Used in resume + outreach.
portfolio_url: ""                  # Optional. Used in creative/tech resumes.
location: "City, State/Country"
work_preference: "remote"          # remote | hybrid | onsite | flexible
visa_status: ""                    # Optional. "US Citizen", "H-1B", "Green Card", etc.

# === Current State ===
current:
  title: "Current Job Title"
  company: "Current Company"
  years_experience: 8              # Total years of professional experience

# === Target ===
target:
  primary_role: "Senior Product Manager"
  secondary_roles:
    - "Director of Product"
  industries:
    - "SaaS"
  seniority: "senior"              # entry | mid | senior | lead | director | vp | c-suite
  exclude_keywords:
    - "Junior"

# === Skills ===
skills:
  - "Product Strategy"
  - "SQL"

# === Credentials (for regulated industries) ===
credentials:
  - type: "PMP"
    status: "Active"               # Active | Expired | In Progress
    state: ""
    number: ""
    expiry: ""

# === Narrative ===
narrative:
  headline: "Product leader who turns user research into revenue"
  story: "..."
  superpowers: "..."

# === Work History (parsed from resume) ===
work_history:
  - title: "Senior Product Manager"
    company: "Acme Corp"
    dates: "Jan 2022 - Present"
    highlights:
      - "Launched 3 products generating $4M ARR"

# === Education ===
education:
  - degree: "BS Computer Science"
    school: "State University"
    year: 2018

# === Compensation ===
compensation:
  target: "$160,000"
  minimum: "$140,000"
  currency: "USD"

# === Proof Points ===
proof_points:
  - "Launched 3 products totaling $4M ARR at Acme Corp"

# === Portfolio / Projects ===
portfolio:
  - url: "https://yoursite.com/case-study"
    description: "Product case study"

# === Persona Modifiers ===
persona:
  recent_graduate: false
  career_changer: false
  career_returner: false
  international: false
  gap_explanation: ""
```

## Notes

- `work_history` is the most important field for accurate evaluations.
  It's populated automatically when the user pastes their resume during setup.
- `credentials` only matter for regulated industries (Healthcare, Legal,
  Trades, Non-Software Engineering, Finance, Education, Government).
- `persona` modifiers adjust scoring weights. See scoring-rubric.md.
