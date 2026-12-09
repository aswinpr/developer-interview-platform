# Quickstart: Subject and Topic Practice Selection

## Prerequisites

- Docker Compose services or equivalent local MongoDB, Django backend, and Vite frontend are available.
- The `syllabus` and `questions` seed/import workflows have populated the configured `developer_interview_db` database.
- At least one published question exists for the selected role and subject.

## Run and validate

1. Start the app using the repository's documented Docker Compose workflow (or start the backend and frontend with their existing project commands).
2. Open `/practice` and select a role. Confirm the subject selector is populated from currently eligible published inventory.
3. Select a subject and verify the live count updates for the selected difficulty/category.
4. Select **All Topics in Subject** and start practice; confirm every returned question has that role and subject.
5. Select **Select Specific Topics**, choose one topic and then multiple topics; confirm only selected topics appear.
6. Reduce inventory/filter to fewer questions than the requested count; verify the session contains only the available in-scope questions and is not padded.
7. Select a combination with zero matches; confirm the count is zero, Start is disabled, and the inline message guides the candidate to adjust subject/topics/filters.
8. Change role and subject after selecting topics; confirm stale topic selections are cleared.

## API checks

Use the parameter names and response invariants in [contracts/practice-selection.md](./contracts/practice-selection.md). Verify that both availability counts and question retrieval always constrain `status` to `published`; selected-topic retrieval uses the selected subject and topic list together. The [data model](./data-model.md) documents current persisted field names and the subject/topic identity constraint.

## Implementation validation

- Backend: run focused tests for options aggregation, count parity, scope validation, `$in` topic filtering, published-only filtering, and short-inventory behavior.
- Frontend: run the existing Vite production build and manually exercise the selection/reset/empty-state flows above.
- No database migration is expected; ensure existing question-list clients remain compatible when new scope parameters are absent.
