# Threshold evidence (for Hannan)

Question-mode analysis on `data/index_v2`. Backend `retrieval_min_score` is **not** changed — this only reports what alternate cutoffs would do.

Top passage = FAISS rank-1 after subject filter (min_score temporarily 0). On-topic = topic word (or compound part, singular/plural) in title or text.

## Score distribution of the top passage

| Group | n | min | 25th | median | 75th | max |
|-------|--:|----:|-----:|-------:|-----:|----:|
| On-topic | 168 | 0.328 | 0.488 | 0.581 | 0.671 | 0.804 |
| Off-topic | 79 | 0.301 | 0.401 | 0.488 | 0.559 | 0.823 |

## Hit rate vs min_score cutoff

Hit = ≥1 passage at/above cutoff that passes the keyword gate and is on-topic. Off-topic through = questions where an off-topic usable passage clears the cutoff but no on-topic usable passage does.

| min_score | Hit rate | Hits | Off-topic through |
|----------:|---------:|-----:|------------------:|
| 0.35 | 81.2% (203/250) | 203 | 5 |
| 0.40 | 72.0% (180/250) | 180 | 4 |
| 0.45 | 62.8% (157/250) | 157 | 5 |

