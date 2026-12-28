---
type: schema
table: components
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
  kind:
    type: string
    required: true
    enum: [actor, external, group, process, table, document]
  technology:
    type: string
    required: false
  proof:
    type: string
    required: false
  reads:
    type: string[]
    required: false
  writes:
    type: string[]
    required: false
  calls:
    type: string[]
    required: false
  sends:
    type: string[]
    required: false
  runs:
    type: string[]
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
  Purpose:
    type: markdown
    required: true
  Rules:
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

# components

Every part of the system, and every outside party it touches. Together the rows are the end state. The rows that are closed are the current state.

A part lists the group it belongs to in `downstream`. `reads`, `writes`, `calls`, `sends` and `runs` list the components this one acts on.

`proof` is the command that shows a closed part works, run from the root of the repository. Groups, people and outside services need none.
