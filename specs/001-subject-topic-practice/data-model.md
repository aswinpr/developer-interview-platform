# Data Model: Subject and Topic Practice Selection

## Existing persisted entities

### Published question (`questions` collection)

| Field | Stored shape | Feature use |
|---|---|---|
| `question_id` | string | Stable question identifier |
| `roles` | string array | Role eligibility; exact role membership filter |
| `subject_group` | string | Stored subject discriminator (API/UI may call it `subject`) |
| `topic` | string | Stored topic label; selected-topic query uses `$in` |
| `difficulty` | string | Existing optional difficulty filter |
| `interview_category` | string | Existing optional category filter |
| `status` | string | Must equal `published` for options counts and retrieval |
| question/answer fields | strings/arrays | Listing serializer omits answer-bearing fields |

This feature adds no persistent fields or migration. In particular, `subject` and `category` are not current stored keys; the persisted equivalents are `subject_group` and `interview_category`.

### Syllabus (`syllabus` collection)

One master document keyed by `software_engineering_interview_syllabus_v1`; includes `role_categories`, `core_syllabus` (nested subject-to-topic arrays/maps), and `technology_specific`. It defines taxonomy, not live question availability.

## Request-scoped practice selection

No database entity is created. The browser submits the current values as query parameters:

| Field | Type | Validation |
|---|---|---|
| `role` | string | Required for a scoped practice session; must be a role with eligible published questions |
| `subject` | string | Required; resolves to stored `subject_group` |
| `scope` | enum | `all_topics` or `selected_topics` |
| `topics` | repeated query parameter/list of strings | Required and non-empty for `selected_topics`; ignored/empty for `all_topics`; every item must belong to the selected subject's eligible topic set |
| `difficulty` | optional string | Existing filter semantics |
| `category` | optional string | API name mapped to stored `interview_category` |
| `limit` / `offset` | integers | Existing bounds; return available matching results only |

## Availability response

The options response represents only published questions matching role and the current optional difficulty/category filters. It includes subjects and nested topic choices with counts computed from those same eligible records, plus a matching count for the current subject/scope/topics selection. Topic counts are counts of questions, not distinct topic totals. The exact hierarchy mapping must account for the current leaf-label `topic` storage and avoid merging identical topic labels from different subjects.

## Query invariants

- Every count and retrieval filter includes `status: "published"`.
- Role, subject, and optional filters are conjunctive.
- `all_topics` matches every eligible topic within the chosen subject.
- `selected_topics` uses `topic: { "$in": topics }` and cannot include topics outside that subject.
- Count and fetch use identical scope/filter semantics.
- A result set smaller than requested is valid; no out-of-scope padding is permitted.
