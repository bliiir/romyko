---
type: schema
table: decisions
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
  decided:
    type: date
    required: true
  created:
    type: datetime
    required: false
  modified:
    type: datetime
    required: false

h1:
  required: false

sections:
  Decision:
    type: markdown
    required: true
  Why:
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

# decisions

Every decision about the project. These are the rules. A decision is in force while it is closed and has no `Dropped` section.

A changed decision is a new row with the old one in `upstream`. The old row gets a `Dropped` reason and its text is left alone. Why is left out when no reason was given, and holds who agreed and when they were asked. Decision is one paragraph: `romyko rules` prints the whole rule book one rule to a line.
