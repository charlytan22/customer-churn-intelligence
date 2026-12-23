# Would I double the review budget?

A ranking looks very different depending on how many accounts a team can handle. I used two budgets on the same held-out set to see where the extra effort goes.

| Review budget | Boosted trees | Logistic regression | Expected at random |
|---|---:|---:|---:|
| 63 accounts | 58 departures | 49 | 9.65 |
| 126 accounts | 89 departures | 77 | 19.29 |
| Additional 63 | 31 departures | 28 | 9.65 |

The first 63 accounts on the tree list contained 58 customers who left, or 92.1%. The next 63 contained 31, or 49.2%. I would show that second number to someone deciding whether to staff another shift.

![At a 20 percent review budget, 126 accounts include 89 of the 96 historical departures](docs/walkthrough.png)

Select **20%** in the dashboard. The table below the curve shows precision, recall and lift for all strategies. Use **Download curve** to inspect the other 625 possible budgets. The random column is an expectation, so it can contain fractions.

## What I checked before comparing rankings

- I grouped identical input profiles before assigning the training, validation and test sets. The [split tests](test_study.py) also check that changing labels cannot change the assignment.
- I used the validation set to pick the initial model. The dashboard then reads cumulative counts from the held-out set.
- The UCI file has no conversation records. I created a [separate synthetic example](timing.py) to see what happens when a support model reads a closing message written after the prediction deadline. Including that message gives the model information it couldn't have had when the call list was made.

## What the data can't answer

A customer at high risk could have decided to leave regardless of a call. For a future pilot I would compare outcomes for randomly assigned outreach and control groups among eligible customers. I'd also track the cost of extra calls.

In [the notebook](retention.ipynb), run the analysis and change `share` from 10 to 20. The [source and license](README.md#attribution) are in the README.

[View the mobile screenshot](docs/mobile.png) · [Back to the project](README.md)
