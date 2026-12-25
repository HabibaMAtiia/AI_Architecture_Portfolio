# Search comparison

Run on 2026-12-25 16:51 · 25 questions · embeddings: `paraphrase-multilingual-MiniLM-L12-v2`

| Method | Right clause ranked first | Every needed clause in the top 3 | Every needed clause in the top 5 |
|---|---|---|---|
| Meaning only (vectors) | 19 of 25 (76%) | 23 of 25 (92%) | 25 of 25 (100%) |
| Keywords only | 11 of 25 (44%) | 17 of 25 (68%) | 18 of 25 (72%) |
| Hybrid, as used | 15 of 25 (60%) | 22 of 25 (88%) | 22 of 25 (88%) |

The top 5 matters most, because that is what the answer model reads.

## Missed in the top 5

- **Meaning only (vectors):** none
- **Keywords only:** The bottle arrived broken, what should I do?; When will the money be back on my card?; Do you deliver to Kuwait?; Nobody was home when the driver came; I need a tax receipt for my purchase; How do I know my perfume is original?; What should I wear to the office in summer?
- **Hybrid, as used:** The bottle arrived broken, what should I do?; When will the money be back on my card?; How do I know my perfume is original?
