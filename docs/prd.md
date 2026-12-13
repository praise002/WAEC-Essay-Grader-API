# Product requirements

| Situation | What the caller sees |
|---|---|
| Correct or paraphrased point | Marks for it, with the quote that earned them |
| Partly correct point | Partial marks in steps of 0.5 |
| Contradiction or list of keywords | No marks |
| Off-topic answer | Score 0, flag `off_topic`, advice to re-read the question |
| Attempt to instruct the grader | Flag `prompt_injection_detected`; other content still graded |
| Empty answer | Score 0, flag `empty_answer` |
| Invalid request | HTTP 422 |
| Model unavailable | HTTP 502 and no score |

Every successful response has `score`, `max_score`, `feedback` and `points_awarded`.
