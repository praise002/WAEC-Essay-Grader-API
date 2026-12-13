# Retrieval

Each marking point is compared with each sentence of the answer using embeddings and
cosine similarity. Points scoring 0.30 or more go to the model. The threshold is low
on purpose: a relevant point dropped here costs the student marks.

If nothing passes, the answer is off topic and no grading call is made. Without a key, keyword
overlap is used instead. If the embedding call fails, every point goes to the model.

Code: `src/ai/retrieval.py`.
