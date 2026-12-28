---
type: schema
table: activities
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
  priority:
    type: string
    required: true
    enum: [P0, P1, P2, P3]
  owner:
    type: string
    required: true
    enum: [founder, agent]
  created:
    type: datetime
    required: false
  modified:
    type: datetime
    required: false

h1:
  required: false

sections:
  Done when:
    type: markdown
    required: true
  Steps:
    type: markdown
    required: false
  Dropped:
    type: markdown
    required: false

rules:
  reject_unknown_frontmatter: true
  reject_unknown_sections: true
  reject_duplicate_sections: true
---

# activities

The work. An activity lists what it delivers or serves in `downstream`, and the work that has to finish before it can in `upstream`.

`Dropped` says why an activity was closed without being finished.
