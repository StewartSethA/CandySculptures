# Candy creativity laboratory — rules and evolution audit

## Scope
Four generations, 40 distinct admitted candidates per recorded generation, five survivors chosen jointly. All 658,008 five-subsets are scored exactly. Seed 2701 + 101 × zero-based generation. All connections are hot glue on intact commercial candy wrappers. No additional permanent supports. The eight-product catalog is fixed. Geometry, masses, cost, difficulty, timing and quality are modeled estimates. There are 10 human-authored design grammars; this is not open-ended geometric invention.

## R: artifact admissibility
Hard constraints: catalog-only parts, single connected attachment tree, hot-glue joints only, no positive-volume AABB intersection, at least 3 mm of overlap along both transverse axes at each parent attachment, distinct candidates in each batch, five distinct members per complete collection. Initial mutable parameters: 3–6 parts, cost ≤ $3, balance ≥ 0.15. Partial assemblies exist within generation, not in final candidate batches. Cylinder face contact is approximated using its bounding box and is not a verified bond.

## T: traversal
Select a family (65% sample from previous survivors' families, else sample allowed families uniformly), generate from the family's procedural assembly grammar, select candy types and orientations, attempt face attachments at grammar-specified offsets, and optionally add details (30% probability). Reject failed individual attachment operations; reject completed candidates failing R or duplicating a batch signature. Repeat until 40 are accepted (10,000 attempts maximum). Enumerate all five-subsets and maximize E, breaking ties by enumeration order. Store the five as parents for the next generation. Initial allowed families: locomotive, airplane, robot, tower, race car. No actual parent geometry inheritance, crossover, arbitrary mutation or use of unvalued rejected artifacts.

## E: collective value
Each individual criterion is averaged over five members; each diversity criterion is averaged over all ten unordered pairs. All weights are nonnegative and sum to one.

| Criterion | Proxy | Initial E | Adopted E (G2–G4) | Fixed audit |
|---|---|---:|---:|---:|
| Visual appeal | 0.55 family piece-count completeness + 0.25 lateral symmetry + 0.20 capped candy-type count | .15 | .12 | .12 |
| Recognizability | Piece count divided by family target, capped at 1 | .15 | .12 | .14 |
| Clever use | .55 capped candy-type count + .45 capped piece count | .15 | .12 | .10 |
| Physical feasibility | .55 balance + .45 estimated joint contact | .10 | .18 | .20 |
| Affordability | max(0,1−cost/5) | .05 | .06 | .06 |
| Semantic diversity | 1 when family labels differ, else 0 | .20 | .20 | .20 |
| Structural diversity | twice mean absolute feature distance, capped at 1; bounding dimensions, part count, type count, balance | .10 | .10 | .10 |
| Technique diversity | twice mean absolute difference in attachment-axis/sign proportions | .10 | .10 | .08 |

Balance is clipped 0.5 + projected center-of-mass margin / 35 mm; support is the rectangle bounding all ground-level pieces. Contact is mean min(1, transverse AABB overlap area / 180 mm²). Costs are package price / count, plus $0.025 per joint; exclude tax, shipping, tools. Time = 2 + 1.25 × joints + .35 × sideways/downward joints, minutes. Complexity = joint count. Easy if ≤5 parts and balance ≥.65; moderate if ≤8 parts and balance ≥.35; otherwise challenging. None are physically calibrated. No visual model or human ratings used.

## Meta rules
MR: permit edits only to numeric R bounds, T family library/detail/inheritance, or E weights via the listed proposals; do not change glue-only/material constraints or fixed audit. MT: at G2–G4 compare current rules with three proposals per rule family, in R→T→E order, using identical generation seed and parents; adopt each winner before testing the next rule family. R proposals: max parts 10, max cost $5, min balance .35. T proposals: all ten available grammars (add sailboat, butterfly, gift sculpture, bridge, satellite), detail .75, inheritance .20. E proposals (criterion order above): [.12,.12,.12,.18,.06,.20,.10,.10], [.12,.12,.12,.10,.04,.30,.10,.10], [.18,.18,.14,.12,.08,.12,.09,.09]. ME: independent audit with fixed weights in table, require improvement > 0.000001, ties retain current rules. This is sequential local counterfactual search, not a complete search of rule programs or a held-out generalization test. MR/MT/ME themselves were fixed.

## Evolution log

| Generation | Rule changes | Fixed audit | Selected collection (IDs) |
|---|---|---:|---|
| 1 | None | 0.871090 | G1-03, G1-17, G1-21, G1-27, G1-40 |
| 2 | R, T, E | 0.880377 | G2-02, G2-20, G2-23, G2-33, G2-37 |
| 3 | None | 0.884630 | G3-06, G3-13, G3-32, G3-38, G3-40 |
| 4 | None | 0.885344 | G4-05, G4-12, G4-23, G4-27, G4-35 |

G1 establishes baseline. G2: R allows up to ten pieces (larger feasible constructions); T expands available grammars (greater potential variety); E emphasizes feasibility and affordability (slightly improves independently audited selection). G3 and G4: no proposal beats incumbent on the same seed/parents. These are observed surrogate score improvements, not proof of causal real-world benefit.

### All counterfactuals

| Generation | Rule | Proposal | Baseline audit | Trial audit | Result |
|---|---|---|---:|---:|---|
| 2 | R | `{"max_parts":10,"max_cost":3.0,"min_balance":0.15}` | 0.869444 | 0.876346 | Adopted |
| 2 | R | `{"max_parts":6,"max_cost":5,"min_balance":0.15}` | 0.869444 | 0.869102 | Not adopted |
| 2 | R | `{"max_parts":6,"max_cost":3.0,"min_balance":0.35}` | 0.869444 | 0.869444 | Not adopted |
| 2 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.3,"inherit":0.65}` | 0.876346 | 0.880285 | Adopted |
| 2 | T | `{"families":["locomotive","airplane","robot","tower","race car"],"detail":0.75,"inherit":0.65}` | 0.876346 | 0.875575 | Not adopted |
| 2 | T | `{"families":["locomotive","airplane","robot","tower","race car"],"detail":0.3,"inherit":0.2}` | 0.876346 | 0.879237 | Not adopted |
| 2 | E | `[0.12,0.12,0.12,0.18,0.06,0.2,0.1,0.1]` | 0.880285 | 0.880377 | Adopted |
| 2 | E | `[0.12,0.12,0.12,0.1,0.04,0.3,0.1,0.1]` | 0.880285 | 0.879358 | Not adopted |
| 2 | E | `[0.18,0.18,0.14,0.12,0.08,0.12,0.09,0.09]` | 0.880285 | 0.880285 | Not adopted |
| 3 | R | `{"max_parts":10,"max_cost":3.0,"min_balance":0.15}` | 0.884630 | 0.884630 | Not adopted |
| 3 | R | `{"max_parts":10,"max_cost":5,"min_balance":0.15}` | 0.884630 | 0.884630 | Not adopted |
| 3 | R | `{"max_parts":10,"max_cost":3.0,"min_balance":0.35}` | 0.884630 | 0.884630 | Not adopted |
| 3 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.3,"inherit":0.65}` | 0.884630 | 0.884630 | Not adopted |
| 3 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.75,"inherit":0.65}` | 0.884630 | 0.882432 | Not adopted |
| 3 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.3,"inherit":0.2}` | 0.884630 | 0.881647 | Not adopted |
| 3 | E | `[0.12,0.12,0.12,0.18,0.06,0.2,0.1,0.1]` | 0.884630 | 0.884630 | Not adopted |
| 3 | E | `[0.12,0.12,0.12,0.1,0.04,0.3,0.1,0.1]` | 0.884630 | 0.882940 | Not adopted |
| 3 | E | `[0.18,0.18,0.14,0.12,0.08,0.12,0.09,0.09]` | 0.884630 | 0.884630 | Not adopted |
| 4 | R | `{"max_parts":10,"max_cost":3.0,"min_balance":0.15}` | 0.885344 | 0.885344 | Not adopted |
| 4 | R | `{"max_parts":10,"max_cost":5,"min_balance":0.15}` | 0.885344 | 0.885344 | Not adopted |
| 4 | R | `{"max_parts":10,"max_cost":3.0,"min_balance":0.35}` | 0.885344 | 0.885344 | Not adopted |
| 4 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.3,"inherit":0.65}` | 0.885344 | 0.885344 | Not adopted |
| 4 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.75,"inherit":0.65}` | 0.885344 | 0.885316 | Not adopted |
| 4 | T | `{"families":["locomotive","airplane","robot","tower","race car","sailboat","butterfly","gift sculpture","bridge","satellite"],"detail":0.3,"inherit":0.2}` | 0.885344 | 0.884649 | Not adopted |
| 4 | E | `[0.12,0.12,0.12,0.18,0.06,0.2,0.1,0.1]` | 0.885344 | 0.885344 | Not adopted |
| 4 | E | `[0.12,0.12,0.12,0.1,0.04,0.3,0.1,0.1]` | 0.885344 | 0.883377 | Not adopted |
| 4 | E | `[0.18,0.18,0.14,0.12,0.08,0.12,0.09,0.09]` | 0.885344 | 0.882414 | Not adopted |

## Visual inspection
Final sailboat lacks a sail after a failed attachment, despite scoring well. This demonstrates that family labels and part counts are inadequate proxies for recognizability; the final batch is not validated as a set of real-world craft instructions. A future evaluator should inspect the actual rendered geometry without access to family labels and require visible essential features or independent human ratings.