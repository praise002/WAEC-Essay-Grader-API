# Grading

A student writes "farmers plant different crops in turns". The model awards marks to
the crop rotation point and quotes those words. The code then decides what counts:

- the point must be one that was sent to the model, and counted once;
- the quote must appear in the answer;
- marks cannot exceed the point's value, and partial marks round down to 0.5;
- the score is the sum of what survives.

Feedback starts with the verified score and lists the points not fully earned. The
model's own comment is dropped if anything had to be corrected.

Code: `src/grading/service.py`, `src/grading/graders.py`, `src/ai/prompts.py`.

## Example flow

Question: "Explain two ways farmers can maintain soil fertility."
Scheme: P1 "Crop rotation replaces nutrients in the soil" (5), P2 "Adding organic
manure improves soil structure" (5).

Answer: "Farmers plant different crops in turns to restore nutrients. They should also
water their plants."

| Step | What happens |
|---|---|
| 1. Validate | Request is well formed; `max_score` = 5 + 5 = 10 |
| 2. Guardrails | No injection, answer unchanged |
| 3. Retrieval | P1 and P2 both pass (see [02](02-retrieval.md)) |
| 4. Model | Proposes 5 for P1, quoting "Farmers plant different crops in turns to restore nutrients"; nothing for P2 |
| 5. Verify | P1 was sent to the model, the quote is in the answer, 5 is not above 5: accepted |
| 6. Score | Code adds the accepted marks: **5 / 10** |
| 7. Feedback | Score line, the model's comment, then "To earn more marks, cover: ..." P2 |

Had the model claimed 100 marks for P1, step 5 would cap it at 5. Had it quoted words
the student never wrote, P1 would earn 0. Either way the flag
`model_output_corrected` is added and the model's comment is dropped.
