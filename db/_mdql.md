---
type: database
name: "romyko"
views:
- name: end_state
  query: SELECT path, kind, status, title FROM components WHERE Dropped IS NULL ORDER BY path
- name: current_state
  query: SELECT path, kind, title FROM components WHERE status = 'closed' AND Dropped IS NULL ORDER BY path
- name: open_work
  query: SELECT path, priority, status, owner, title FROM activities WHERE status != 'closed' ORDER BY priority
- name: rules_in_force
  query: SELECT path, title FROM decisions WHERE status = 'closed' AND Dropped IS NULL ORDER BY path
- name: needs_agreement
  query: SELECT path, title FROM decisions WHERE status = 'proposed' ORDER BY path
---

# romyko

The control plane. One folder per table, one Markdown file per row.

Every table has the same `status`, `upstream` and `downstream` fields. A reference is written `table/row.md` and may point into any table.

Upstream is what has to be closed before this row can be closed. It does not have to be closed before this row is started. An activity is upstream of the part it delivers. A part is upstream of the group it belongs to and of the goal that needs it. A decision is upstream of the rows it is about, and a minute of the decisions and activities that came out of it. Every link is written on both sides.
