# Practice Selection API Contract

Base path: `/api`. These are public, read-only DRF endpoints consistent with the existing question and syllabus APIs.

## `GET /questions/options/`

Existing parameters remain supported: `role`, `topic`, `difficulty`, `category`. Add optional `subject`, `scope`, and repeated `topics` parameters so the current availability count can describe the active practice selection. `category` maps to Mongo `interview_category`; `subject` maps to `subject_group`.

Response retains existing fields (`count`, `topics`, `categories`, `difficulties`, `topic_counts`) and adds this exact subject hierarchy JSON key and shape:

```json
{
  "subjects": [
    {
      "subject": "Data Structures",
      "count": 12,
      "topics": [
        { "topic": "Arrays", "count": 5 },
        { "topic": "Trees", "count": 7 }
      ]
    }
  ]
}
```

`subjects` is an array of `{ subject, count, topics: [{ topic, count }] }`; do not rename this key or flatten the hierarchy. Subject and topic counts use the same published inventory constrained by the active role, difficulty, and category filters. Group by the `(subject_group, topic)` pair so a topic label shared by different subjects remains separate. The top-level response `count` is the exact number matching the active subject/scope/topics filters. All counts exclude non-published questions.

Errors: `400` for invalid scope or missing required subject/topic selection for the requested scope; `404` is not used for an empty inventory (return zero counts).

## `GET /questions/`

Existing `role`, `topic`, `difficulty`, `category`, `search`, `limit`, `offset` behavior remains available. New parameters:

| Parameter | Meaning |
|---|---|
| `subject` | Required for feature-scoped requests; stored as `subject_group` |
| `scope` | `all_topics` or `selected_topics` |
| `topics` | Repeated/list parameter; required for `selected_topics`, matched with Mongo `$in` |

When any new scope parameter is supplied, validate the complete scope tuple. `all_topics` filters all records under the selected subject; `selected_topics` restricts to provided topics that belong to the selected subject. The query also applies the role, difficulty, category, and existing `status: "published"` filter. Response retains `{count, limit, offset, results}` and never pads beyond matches. Question list results omit `answer`, `explanation`, and `key_points` as they do today.

Errors: `400` for malformed integers, unknown scope, absent subject, empty topic list in topic mode, or topic values outside the selected subject. Empty matching inventory returns `200` with `count: 0` and `results: []`.

## Frontend behavior

`Practice.jsx` loads options through the shared Axios client. Subject selection clears topics; role selection clears subject/topics; changing to whole-subject mode clears topic selection. Topic mode requires one or more topics. Start is disabled while availability is loading, when count is zero, or when required scope is incomplete. The live count and an inline adjustment message are shown before starting.
