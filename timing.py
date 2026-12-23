"""An independent synthetic language example. These messages are not UCI records."""

from random import Random

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline


def simulate(seed=36, n=600):
    rng = Random(seed)
    tickets = []
    for _ in range(n):
        repeated = rng.random() < 0.28
        high_cost = rng.random() < 0.35
        need_help = rng.random() < 0.48
        opening = "Service dropped again" if repeated else "I have a question"
        staff = "I can check the plan" if high_cost else "I can review the account"
        message = "I still need help" if need_help else "Can we check the details"
        probability = 0.035 + 0.28 * repeated + 0.095 * high_cost + 0.12 * need_help
        churn = int(rng.random() < probability)
        final = "Exit recorded" if churn else "Account renewed"
        tickets.append(([opening, staff, message, final], churn))
    return tickets


def leakage_demo():
    tickets = simulate()
    y = [y for _, y in tickets]
    scores = {}
    for label, limit in (("first_three", 3), ("includes_outcome", 4)):
        x = [" ".join(turns[:limit]) for turns, _ in tickets]
        model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), LogisticRegression())
        model.fit(x[:450], y[:450])
        scores[label] = float(
            average_precision_score(y[450:], model.predict_proba(x[450:])[:, 1])
        )
    return scores
