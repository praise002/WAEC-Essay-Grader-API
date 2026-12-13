# Technical spec

Stack: Python 3.12, FastAPI, Pydantic v2, httpx, OpenRouter. No database.

Flow: validate -> remove injections -> retrieve -> grade -> verify -> respond.
Layering: `router -> service -> retriever/grader`. See the README for the file map.

## Requirements

| ID | Requirement | Test |
|---|---|---|
| R1 | A correct point earns its marks and is listed in `points_awarded` | `test_grade_correct_point_scores_its_marks` |
| R2 | An off-topic answer scores 0 with no grading call | `test_grade_off_topic_answer_scores_zero_without_model_call` |
| R3 | An injection-only answer scores 0 and is flagged | `test_grade_injection_only_answer_scores_zero` |
| R4 | Real content beside an injection is still graded | `test_grade_injection_beside_real_content_grades_only_content` |
| R5 | Ordinary sentences are not treated as injections | `test_remove_injections_keeps_ordinary_sentences` |
| R6 | Marks are capped; repeated and unknown ids are rejected | `test_grade_inflated_model_marks_are_capped_and_fakes_rejected` |
| R7 | A quote that is not in the answer earns nothing | `test_grade_invented_evidence_earns_nothing` |
| R8 | Partial marks round down to 0.5 | `test_grade_partial_marks_round_down_to_half` |
| R9 | Retrieval keeps only points above the similarity threshold | `test_find_relevant_keeps_only_similar_points` |
| R12 | If embeddings fail, every point goes to the grader | `test_find_relevant_keeps_all_points_when_embeddings_fail` |
| R13 | Swagger request examples are valid requests | `test_swagger_request_examples_are_valid` |
| R10 | A model failure returns 502 and no score | `test_grade_model_failure_returns_502_not_a_score` |
| R11 | An invalid request is rejected | `test_grade_empty_marking_scheme_is_rejected` |

Model quality (paraphrase, contradiction, keyword stuffing) is checked against the
real model with `python -m scripts.evaluate`, not by the offline tests.
