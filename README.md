# Retention Study · Customer churn under a call budget

If a retention team could review only 63 of 627 accounts, which customers would make the list? I used that question for my student data science portfolio because it gave me a practical way to compare two models.

On the held-out data, the top 63 accounts selected by boosted trees included **58 of the 96 customers who left**. Logistic regression found 49. Those nine extra cases are historical departures. I'd need an outreach experiment to learn whether a call could have prevented any of them.

[Open in Google Colab](https://colab.research.google.com/github/charlytan22/customer-churn-intelligence/blob/main/retention.ipynb) · [View notebook](retention.ipynb) · [Download demo ZIP](https://github.com/charlytan22/customer-churn-intelligence/archive/refs/heads/main.zip) · [What 63 more calls buy](DESIGN.md)

![Capacity chart comparing a boosted tree ranking and logistic regression at a budget of 63 customer reviews](docs/preview.png)

*The point on the curve shows how many historical departures fall within the review budget.*

## Results at the initial budget

| Model | Departures in 63 reviews | Precision | Recall | Average precision | ROC AUC |
|---|---:|---:|---:|---:|---:|
| Logistic regression | 49 | 77.8% | 51.0% | 0.782 | 0.941 |
| Histogram gradient boosting | 58 | 92.1% | 60.4% | 0.906 | 0.979 |

Random selection would include an expected 9.65 departures. Drag the capacity control, switch models and download the curve. The browser recomputes the operating metrics using the actual cumulative held-out outcomes, without exposing account-level contact information.

## Why I split the data by profile

The label records churn at month 12. Inputs cover the first nine months. The source contains 3,150 records and 300 exact repeats beyond their first occurrences. I kept each of 2,785 distinct nine-feature profiles in one partition so an identical profile could never appear in both training and test data. The training, validation and test sets contain 1,899, 624 and 627 rows respectively. There is no stable customer ID or suitable calendar for testing an actual future cohort.

Nine usage, subscription, complaint and tariff features are available. Age, age group, status and the composite customer value are excluded from the main models. A separate validation check examines status. At a 10% validation capacity rounded up to 63, the tree ranking found 57 departures versus 51 for the linear model. I used that validation result to choose the initial model, then compared the rankings on the test set. One split does not establish generalization to a different provider, country or time period.

The notebook includes a separate language experiment on 600 synthetic support conversations. Reading the closing turn leaks the outcome. The first three turns are the admissible features. The UCI records contain no transcripts.

## Run the study

Extract the demo ZIP and open `index.html` to try the slider. To train both models, open the Colab link above and choose **Runtime → Run all**. The notebook embeds a compressed CSV, so it runs without Drive access. The reference environment used Python 3.12 and scikit-learn 1.7.2. Other versions can give slightly different rankings.

```sh
python -m pip install -r requirements.txt
python study.py
python -m unittest -v
```

[study.py](study.py) retrains both models and generates [data.js](data.js). [timing.py](timing.py) holds the synthetic leakage experiment.

## Attribution

[**Iranian Churn**](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset), UCI Machine Learning Repository (2020), [DOI 10.24432/C5JW3Z](https://doi.org/10.24432/C5JW3Z), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The redistributed CSV normalizes line endings. The notebook compresses that copy and standardizes whitespace in column names during loading. Model outputs and the synthetic examples are separate analyses.

The outreach question was inspired by [Maxime Wolf and Dilan SriDaran’s Comcast project](https://www.maximewolf.com/projects/MIT_Capstone_Project/). No Comcast data is used.
