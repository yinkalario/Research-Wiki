---
type: student_note
student: "[[students/{{year_name}}/{{name}}]]"
paper: "{{short name}}"
paper_archive: receipts
paper_version: "{{latest archived version and kind, or unknown}}"
paper_stage: "{{current verified stage, including unresolved submission if applicable}}"
paper_as_of: {{YYYY-MM-DD}}
paper_next: "{{next action or unknown}}"
paper_lead: "[[students/{{current_lead_folder}}/{{current_lead_name}}]]"
aliases: []
materials: []
material_hashes: []
missing_materials: []
---

# {{short name}} · {{current title}}

<!-- State what changed, what remains unarchived and where to verify the next step.
Add date for the first known event. If lead is unknown, use the literal unknown. -->

## Manuscripts, reviews and responses

<!-- Relate each dated version to its registered original, venue, paper ID, page anchors,
reviews and the response it supersedes. Record changed titles as aliases. -->

## Archived versions

<!-- One row per registered original, keyed by sha256:<64 hex>. Kind is manuscript,
review, response or other. Give the full version label. Mark just one current,
others history, parallel or support. See students.md before filing. -->

| SHA-256 | Kind | Version | Role |
|---|---|---|---|

## Advisor feedback

<!-- Keep each round verbatim with date, scope and version. Link to the exact material
with the Version as the link label. Check its bytes. Label any synthesis separately. -->

## Decisions, handover and next action

<!-- Link the original student and successor, the handover date and scope, outstanding
checks and the evidence for actual submission and results. Keep unknown outcomes explicit. -->
