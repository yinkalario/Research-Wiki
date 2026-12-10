# Task card: student meeting prep, status or feedback

Detailed rules: SCHEMA section 12, WORKFLOW sections 19–20. Student records are private: keep them out of public pages, exports and external searches.

1. Resolve the student profile under `students/<year_name>/`. Ask if two students or dates remain plausible.
2. Prep only: inspect the student's `Inbox/` and any material supplied in the session.
   - New material: file it per section 19 (hash, dated `materials/`, meeting note with paired `materials`/`material_hashes`, profile update), validate with `python3 _system/lint.py`, then clear the verified Inbox copies (section 19 step 7), then brief from the updated records.
   - No new material, or the user asked for read-only: stay read-only and name any unfiled material.
3. Read the profile, the previous relevant meeting and open actions; open only the records the question concerns.
4. Prep output: changes since the last meeting, questions to ask, open commitments, and zero to three papers, each grounded in a current blocker or decision, with the part that may not transfer.
5. Status: as-of date, latest supported progress, blockers, next action. Feedback: a draft for the advisor with specific next steps and unknowns.
6. Keep student-reported results, advisor instructions and agent inference distinguishable. Write recommendations or feedback decisions only when the advisor asks.
