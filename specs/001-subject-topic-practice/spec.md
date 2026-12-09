# Feature Specification: Subject and Topic Practice Selection

**Feature Branch**: `[001-subject-topic-practice]`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "I want an interview question practice section. Most of the things are already there, but I need to be able to select the whole subject topics when a subject is selected, and topic-wise selection should also be there."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Practice a whole subject (Priority: P1)

As a candidate preparing for an interview, I want to select a subject and practice across all of its topics so I can review the subject without choosing each topic individually.

**Why this priority**: Subject-wide practice is the main requested capability and removes the effort of individually selecting every topic in a subject.

**Independent Test**: Choose a subject with multiple topics, start practice, and confirm the session includes eligible questions from across that subject's topics.

**Acceptance Scenarios**:

1. **Given** practice options are available for a role, **When** the candidate selects a subject, **Then** the subject-wide option includes questions from all eligible topics under that subject.
2. **Given** a subject has no eligible published questions for the remaining filters, **When** the candidate selects it, **Then** the candidate is told that no matching questions are available and can change the selection.

---

### User Story 2 - Practice selected topics (Priority: P1)

As a candidate, I want to select one or more individual topics within a subject so I can focus practice on specific areas.

**Why this priority**: Topic-level focus is the other explicitly requested selection mode and gives candidates control over their preparation.

**Independent Test**: Select one topic and then multiple topics within a subject, start practice, and confirm only questions matching the selected topic set are presented.

**Acceptance Scenarios**:

1. **Given** a subject has selectable topics, **When** the candidate selects one topic, **Then** the session contains matching questions only.
2. **Given** a subject has selectable topics, **When** the candidate selects multiple topics, **Then** the session may include questions from each selected topic and excludes unselected topics.
3. **Given** a candidate has selected topics, **When** they switch to whole-subject selection, **Then** the individual topic selection is cleared and the subject-wide scope is clearly shown.

---

### User Story 3 - Combine subject/topic scope with existing filters (Priority: P2)

As a candidate, I want subject and topic selection to work with the existing role, difficulty, category, and question-count choices so I can tailor a practice session.

**Why this priority**: Preserving the existing practice workflow makes the new selection useful without disrupting current ways of narrowing questions.

**Independent Test**: Set a role, subject or topic selection, and another existing filter; start practice and confirm every presented question satisfies the chosen filters.

**Acceptance Scenarios**:

1. **Given** the candidate has chosen a subject or topics and additional filters, **When** practice begins, **Then** all presented questions match the combined selection.
2. **Given** the filters return fewer questions than the requested count, **When** practice begins, **Then** the candidate receives the available matching questions without unrelated questions being added.

### Edge Cases

- A subject has no topics or its topics have no published questions for the current role and filters.
- A selected topic becomes unavailable after the candidate changes role or another filter; stale selections are removed or clearly invalidated.
- The subject contains more eligible questions than the chosen question count; practice uses only the requested count, subject to availability.
- No questions match a combination of subject/topic and existing filters; practice does not start with questions outside that selection and provides a useful recovery path.
- A subject has a large number of topics; whole-subject selection remains distinct from selecting a single topic and does not require manually checking each topic.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The practice section MUST let a candidate choose a subject from the available syllabus for the selected role.
- **FR-002**: For a selected subject, the practice section MUST offer a whole-subject scope that includes eligible questions from all topics under that subject.
- **FR-003**: For a selected subject, the practice section MUST let a candidate choose one or more individual topics and limit practice to those topics.
- **FR-004**: The practice section MUST make the active scope (whole subject or selected topics) apparent before practice starts.
- **FR-005**: The practice section MUST apply the selected role, difficulty, interview category, question count, and subject/topic scope together when determining practice questions.
- **FR-006**: The practice section MUST show the number of matching available questions for the current selection and update it when the selection or applicable filters change.
- **FR-007**: The practice section MUST prevent starting a session when no matching questions are available and MUST explain how the candidate can adjust the selection.
- **FR-008**: When role or subject changes invalidate selected topics, the practice section MUST clear or explicitly mark those topics as unavailable before practice starts.
- **FR-009**: Starting practice MUST NOT include questions outside the candidate's active subject/topic scope merely to meet the requested question count.
- **FR-010**: Existing practice behavior unrelated to subject/topic selection MUST remain available.

### Key Entities *(include if data involved)*

- **Subject**: A top-level area in the interview syllabus, available within the candidate's selected role and containing topics.
- **Topic**: A selectable sub-area belonging to a subject and associated with eligible practice questions.
- **Practice selection**: The candidate's current role, subject, scope mode, selected topic set (when applicable), and existing question filters for one practice start.
- **Practice question**: A published question associated with a role and subject/topic and eligible for a practice selection.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Candidates can start whole-subject practice without individually selecting topics.
- **SC-002**: In validation of practice sessions, 100% of presented questions match the selected subject and, for topic-level selection, one of the selected topics.
- **SC-003**: Candidates can select a subject, switch between subject-wide and topic-level scope, and start practice in under 1 minute in a usability walkthrough.
- **SC-004**: When no questions match the active selection, 100% of attempts provide a clear empty-state message and no out-of-scope questions.

## Assumptions

- The existing syllabus provides a subject-to-topic hierarchy and the question bank associates published questions with that hierarchy.
- Subject/topic selection is part of configuring a practice session; saving selections as preferences or tracking practice history is outside this feature.
- Existing role, difficulty, category, and question-count controls remain available and retain their current meaning.
- If the question bank offers fewer questions than requested, the session may contain fewer questions, but must not broaden the selected scope.
