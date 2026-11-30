# onboard/

Receipts from `onboard.py`, one JSON file per org per list: `onboard/<list>/<slug>.json`.
Each says which event page was found and how (`linked_via`), the four page checks, every reading
method tried with what it returned, and up to 3 sample events. Whole pages are never stored.

- `queue.json`: pushing a change to it starts the "Onboard (no secrets)" GitHub job.
- `queue_done.json`: written by the job when it finishes, with the same `id`.
- `<slug>.review.json`: a Haiku review of an UNSURE receipt (`briefs/ONBOARD_REVIEW.md`).
- `<list>/_test_marks.csv`, `<list>/_test_feed.csv`: Step 6-7 results.
- `onboard_apply.py` writes the tags into `<list>_methods.csv` from these files only.
