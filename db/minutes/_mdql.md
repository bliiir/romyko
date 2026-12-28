---
type: schema
table: minutes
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
  held:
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
  Discussed:
    type: markdown
    required: true
  Open questions:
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

# minutes

What was said in a session. A minute lists the decisions and activities that came out of it in `downstream`.

`Open questions` holds everything still open, carried over from the session before, so the latest minute is the whole list.
