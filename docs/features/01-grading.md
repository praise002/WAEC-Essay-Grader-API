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
