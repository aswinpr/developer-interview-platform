---

description: "Ordered implementation tasks for subject and topic practice selection"
---

# Tasks: Subject and Topic Practice Selection

**Input**: Design documents in `/specs/001-subject-topic-practice/` (`spec.md`, `plan.md`, `data-model.md`, `contracts/practice-selection.md`, and `quickstart.md`).

**Organization**: Tasks are grouped by user story. Backend tests are explicitly required by the feature request and are ordered before implementation. No setup, migrations, or new persistence are needed.

## Phase 1: User Story 1 - Practice a whole subject (Priority: P1, MVP)

**Goal**: Provide an exact subject/topic availability contract and allow practice across every eligible topic under the selected subject.

**Independent Test**: With published questions in multiple subjects and topics, query options and start whole-subject practice; counts and returned questions include all and only eligible questions for the selected subject and existing filters.

### Tests

- [X] T001 [P] [US1] Add options and retrieval API tests for exact `subjects` response shape and whole-subject selection in `backend/tests/`.
- [X] T002 [P] [US1] Add API regression tests proving empty inventory returns HTTP 200 with zero counts/results and retrieval never pads when available questions are fewer than `limit` in `backend/tests/`.

### Implementation

- [X] T003 [US1] Lock the `/api/questions/options/` hierarchy to the exact `subjects` array shape `{ subject, count, topics: [{ topic, count }] }` in `specs/001-subject-topic-practice/contracts/practice-selection.md`.
- [X] T004 [US1] Aggregate published question counts by `(subject_group, topic)` for active `role`, `difficulty`, and `category` filters, preserving duplicate topic labels across subjects and returning `subjects` in the contracted shape in `backend/apps/question_bank/views.py`.
- [X] T005 [US1] Validate the `all_topics` subject scope and apply the selected `subject` as `subject_group` to both options counts and question retrieval in `backend/apps/question_bank/views.py`.

**Checkpoint**: The contract and whole-subject API behavior are independently verifiable; empty inventories are zero-result responses and retrieval is never padded.

---

## Phase 2: User Story 2 - Practice selected topics (Priority: P1)

**Goal**: Select one or more topics within a subject, isolate same-named topics across subjects, and reject incomplete or out-of-subject selections.

**Independent Test**: In a fixture with a topic label shared by two subjects, select one and then multiple topics for one subject; selected-topic options counts and results include only those subject/topic pairs. Invalid scope tuples and topics outside the subject return HTTP 400.

### Tests

- [X] T006 [P] [US2] Add backend API tests for multi-topic `selected_topics` retrieval using `$in` together with `subject_group`, including same-label topics in another subject, in `backend/tests/`.
- [X] T007 [P] [US2] Add backend API tests that invalid scopes, missing required subject/topics, and topic values outside the selected subject return HTTP 400 on both `/api/questions/options/` and `/api/questions/` in `backend/tests/`.

### Implementation

- [X] T008 [US2] Validate `subject`, `scope` (`all_topics` or `selected_topics`), and nonempty `topics` for selected-topic scope; verify requested topics belong to the selected subject's eligible published topic set and return HTTP 400 for invalid tuples in `backend/apps/question_bank/views.py`.
- [X] T009 [US2] Apply selected-topic filters as `topic: { "$in": topics }` paired with `subject_group` on both options count and question retrieval, returning HTTP 200 with zero results for valid but empty inventory in `backend/apps/question_bank/views.py`.

**Checkpoint**: Selected-topic API behavior and validation pass independently, including cross-subject label isolation.

---

## Phase 3: User Story 3 - Combine scope with existing filters (Priority: P2)

**Goal**: Integrate subject and topic scope into the existing practice setup, preserve role/difficulty/category/question-count controls, and give clear live availability guidance.

**Independent Test**: In the practice page, change role, subject, scope, topics, difficulty, and category; verify selection resets where required, the live count tracks the matching API result, Start is disabled for zero or incomplete topic selection, and started requests retain all active filters.

### Implementation

- [X] T010 [US3] Extend the shared options and questions API client calls to send `subject`, `scope`, and repeated `topics` parameters while retaining existing filter and pagination parameters in `frontend/src/api/client.js`.
- [ ] T011 [US3] Add subject selector, explicit “All Topics in Subject” / “Select Specific Topics” scope controls, and multi-select topic controls driven by the exact `subjects` options response in `frontend/src/pages/Practice.jsx`.
- [X] T012 [US3] Reset stale subject/topic state on role changes and topic state on subject or scope changes; show live matching count and inline adjustment guidance; disable Start while loading, at count zero, or when selected-topic scope is incomplete in `frontend/src/pages/Practice.jsx`.
- [X] T013 [US3] Start the practice session with the selected role, subject, scope, topics, and existing filters without broadening scope to meet the requested limit in `frontend/src/pages/Practice.jsx`.

**Checkpoint**: The complete selection flow is usable with existing filters and clearly explains zero or incomplete availability.

---

## Phase 4: Polish and cross-cutting validation

- [X] T014 Run the focused question options/retrieval tests covering whole-subject, multi-topic, cross-subject isolation, empty inventory, invalid scope/mismatched topics, and short inventory in `backend/tests/`.
- [X] T015 Run the production frontend build with `npm run build` from `frontend/` and resolve any build failures in `frontend/src/api/client.js` and `frontend/src/pages/Practice.jsx`.
- [X] T016 Walk through the quickstart scenarios and confirm request/response behavior remains compatible when no new scope parameters are supplied in `specs/001-subject-topic-practice/quickstart.md` and `specs/001-subject-topic-practice/contracts/practice-selection.md`.

---

## Dependencies and Execution Order

### Story dependencies

- **US1 (P1)**: First; establish the response contract and subject-wide availability/retrieval. MVP scope.
- **US2 (P1)**: Depends on US1's subject discriminator and options hierarchy; adds selected-topic validation and filtering.
- **US3 (P2)**: Depends on the options contract and both backend scopes (US1/US2) to integrate the complete UI flow.
- **Polish**: Depends on implementation of all desired stories.

### Parallel opportunities

- T001 and T002 can be written in parallel because they cover separate test scenarios/files or test groups under `backend/tests/`.
- T006 and T007 can be written in parallel; each covers distinct validation behavior in `backend/tests/`.
- Once T004–T005 establish the API payload and whole-subject request, frontend API/UI work can proceed against the contract while T008–T009 implement selected-topic handling; integrate and validate before T013/T016.
- T014 and T015 can run independently after their respective backend and frontend implementation tasks are complete.

## Implementation Strategy

1. Deliver US1 first as the MVP: lock the JSON contract, test it, and implement whole-subject counts and retrieval.
2. Add US2 validation and multi-topic filtering, with explicit tests for cross-subject same-label isolation and malformed selections.
3. Integrate US1/US2 in the practice page, preserving existing filters and providing live count/reset/empty-state behavior.
4. Run focused backend tests, the requested frontend production build, and the quickstart compatibility checks.
