
import json


class PromptBuilder:
    def build_question_prompt(
        self,
        role,
        topic_path,
        difficulty,
        count,
        experience_level=None,
    ):
        topic = " / ".join(topic_path)

        return f"""
You are an experienced software engineering interviewer.

Generate exactly {count} original interview questions.

TARGET ROLE:
{role}

APPROVED SYLLABUS TOPIC:
{topic}

DIFFICULTY:
{difficulty}

EXPERIENCE LEVEL:
{experience_level or "General"}

STRICT REQUIREMENTS:
1. Every question must test the approved syllabus topic above.
2. Do not generate questions about neighboring or unrelated topics.
3. Do not repeat questions or paraphrase the same question.
4. Ensure the answer is technically accurate.
5. Include a clear explanation that teaches the underlying concept.
6. Use examples or code snippets in strings when useful.
7. Keep questions appropriate for the target role and experience level.
8. Do not claim that a question was asked by a specific company.
9. Do not return Markdown fences or text outside the JSON object.
10. Return exactly {count} question objects.

Return this JSON structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "answer": "Complete answer",
      "explanation": "Detailed explanation",
      "key_points": ["Point one", "Point two"],
      "question_type": "conceptual",
      "interview_category": "technical",
      "tags": ["relevant-tag"]
    }}
  ]
}}

Valid question_type values include conceptual, coding, practical,
and scenario. Use technical as the interview_category unless another
category is clearly more appropriate.

Return JSON only.
""".strip()

    def build_review_prompt(self, role, topic_path, difficulty, question):
        return f"""
Review this proposed developer interview question.

Role: {role}
Approved topic: {" / ".join(topic_path)}
Difficulty: {difficulty}

Question:
{json.dumps(question, ensure_ascii=False)}

Assess:
- relevance to the exact approved topic
- technical correctness
- clarity and usefulness
- suitability for the requested difficulty
- whether the answer and explanation are consistent

Return JSON only:
{{
  "approved": true,
  "topic_relevant": true,
  "technically_correct": true,
  "feedback": "Brief explanation of the decision"
}}

Set approved to false if the question is off-topic, incorrect,
ambiguous, or unsuitable for the requested difficulty.
""".strip()
