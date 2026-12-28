---
type: schema
table: goals
primary_key: path

frontmatter:
  title:
    type: string
    required: true
  status:
    type: string
    required: true
    enum: [proposed, open, active, blocked, closed]
  upstream:
    type: string[]
    required: false
  downstream:
    type: string[]
    required: false
  blocked_by:
    type: string
    required: false
  created:
    type: datetime
    required: false
  modified:
    type: datetime
    required: false

h1:
  required: false

sections:
  Outcome:
    type: markdown
    required: true
  Measure:
    type: markdown
    required: true
  Dropped:
    type: markdown
    required: false

rules:
  reject_unknown_frontmatter: true
  reject_unknown_sections: true
  reject_duplicate_sections: true
---

# goals

What we want. A goal lists the components and activities it needs in `upstream`.
