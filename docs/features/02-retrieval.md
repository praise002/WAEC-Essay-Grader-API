# Retrieval

Each marking point is compared with each sentence of the answer using embeddings and
cosine similarity. Points scoring 0.30 or more go to the model. The threshold is low
on purpose: a relevant point dropped here costs the student marks.

If nothing passes, the answer is off topic and no grading call is made. Without a key, keyword
overlap is used instead. If the embedding call fails, every point goes to the model.

Code: `src/ai/retrieval.py`.

## Example flow

The answer is split into sentences. Each point is compared with each sentence and with
the whole answer, and its **best** score is used. Real scores from
`text-embedding-3-small`:

Answer: "Farmers plant different crops in turns to restore nutrients. They should also
water their plants."

| Point | Sentence 1 | Sentence 2 | Whole answer | Best | Sent to model? |
|---|---|---|---|---|---|
| P1 crop rotation | 0.64 | 0.28 | 0.54 | 0.64 | Yes |
| P2 organic manure | 0.36 | 0.19 | 0.30 | 0.36 | Yes |

P2 is sent although the student never mentions manure: it is on a related topic.
Retrieval only asks "could this be relevant?". The model then awards P2 nothing.

Answer: "My favourite club won the match."

| Point | Best | Sent to model? |
|---|---|---|
| P1 | 0.02 | No |
| P2 | 0.09 | No |

Nothing passes 0.30, so the response is score 0 with flag `off_topic` and grader
`none`. No grading call is paid for.
