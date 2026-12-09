# Research: Subject and Topic Practice Selection

## Decision: Extend the current question-bank read APIs

`question_options` in `backend/apps/question_bank/views.py` is the existing source for live availability. Extend its response with subject entries and topic counts calculated against the same effective question filters; keep `/questions/` as the fetch endpoint and add validated subject/scope/topics parameters. This avoids a parallel API family and keeps the frontend on its established Axios client.

**Rationale**: Current options already return count, topics, categories, difficulties, and aggregate `topic_counts`; question list already enforces `status: "published"`, role, topic, difficulty, and interview category. `Practice.jsx` requests these options and retrieves sessions from these routes.

**Alternatives considered**: A dedicated practice endpoint could isolate session semantics, but would duplicate the existing list endpoint and require additional routing. A taxonomy-only options response cannot provide live counts, so the counts must be computed from `questions`.

## Decision: Treat Mongo question documents as the eligibility source of truth

Current imported question records require `roles` (array), `subject_group`, `topic`, `difficulty`, `interview_category`, and `status`. The requested names `subject` and `category` are not current storage keys. Query the stored names (`subject_group`, `interview_category`) and expose stable API fields named `subject`/`category` only if useful to the client; do not silently query nonexistent keys.

**Rationale**: `backend/apps/question_bank/management/commands/import_questions.py` validates the current keys and creates indexes on `status`, `roles`, `topic`, and `difficulty`. Sample data confirms plain leaf-topic labels and legacy/lowercase difficulty/category values.

**Alternatives considered**: Renaming persisted fields would require a data migration/backfill and compatibility work beyond this feature. Adding duplicated stored aliases risks drift and is unnecessary.

## Decision: Derive selectable hierarchy from published question matches, aligned to syllabus where possible

Use the imported syllabus taxonomy (`syllabus.core_syllabus` and `technology_specific`) as the authoritative subject/topic hierarchy, then intersect it with distinct subjects/topics and counts from published questions matching role, difficulty, and interview category. Return only entries supported by eligible inventory (or return zero counts explicitly if product wants empty syllabus entries); counts must match current filters. Because question topics are currently leaf labels and some subjects are nested groups, the implementation must define a deterministic subject/topic matching rule based on imported question data and add coverage for ambiguous/repeated leaf labels before relying on taxonomy paths.

**Rationale**: `/syllabus/topics/` exposes canonical nested taxonomy; `questions` currently stores `subject_group` and leaf `topic` separately. The user-requested `subject`/topic hierarchy cannot safely be assumed to be a single stored path.

**Alternatives considered**: Deriving both subjects and topics solely from question `distinct` values is robust for available inventory but may omit canonical taxonomy metadata. Returning the full taxonomy without inventory intersection would allow zero-count choices; whichever response shape is implemented must keep exact live counts and ensure selecting a subject maps to exactly its questions.

## Decision: Make the server enforce exact scope and return fewer questions when inventory is short

The question retrieval query always starts with `status: "published"`; role, stored subject group, difficulty, and category are conjunctive filters. `all_topics` scopes to the selected subject; `selected_topics` requires a non-empty list and uses `topic: { $in: [...] }`. The request limit remains bounded by the existing list endpoint. Never fill a short result set from outside these filters.

**Rationale**: Enforces FR-005/009 server-side even if browser state is stale or manipulated. Existing list endpoint already supports bounded pagination and published-only projection.

**Alternatives considered**: Client-side filtering is not authoritative and can under-fetch because pagination occurs before filtering. Padding from the broader question pool violates selected scope.

## Decision: Reset dependent browser selection and gate start from the live count

In `Practice.jsx`, role changes clear subject/topics and refresh options; subject changes clear selected topics; scope changes to all-topics clears topic selection. Topic-wise mode requires at least one selected topic. Use the options count for the exact active filters and disable Start while loading or when zero; show a recovery message suggesting subject/topic/filter adjustments.

**Rationale**: Follows existing controlled React state and async availability effect patterns while satisfying FR-006–008.

**Alternatives considered**: Preserve topic selections across subjects/roles and mark invalid options; clearing is simpler and is explicitly allowed by FR-008.
