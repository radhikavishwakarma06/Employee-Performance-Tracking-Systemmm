
# model.py

import joblib
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

# Train the Linear Regression model
def train_model(data):
    X = []
    y_score = []

    for emp in data:
        try:
            features = [
                int(emp['attendance']),
                int(emp['task_score']),
                int(emp['teamwork_score']),
                int(emp['feedback_score'])
            ]
            X.append(features)
            y_score.append(float(emp['overall_score']))
        except KeyError:
            continue

    if not X:
        raise ValueError("No valid training data")

    X_train, _, y_train, _ = train_test_split(X, y_score, test_size=0.2, random_state=42)
    model = LinearRegression()
    model.fit(X_train, y_train)

    joblib.dump(model, "score_model.pkl")

    return "Score prediction model trained and saved successfully."


# Simple rules to assign category based on predicted score
def get_category_from_score(score):
    if score >= 85:
        return "Excellent"
    elif score >= 70:
        return "Average"
    elif score >= 50:
        return "Below Average"
    else:
        return "Needs Improvement"


# Predict overall score and derive category from it
def predict_performance(attendance, task, teamwork, feedback):
    features = np.array([[attendance, task, teamwork, feedback]])

    model = joblib.load("score_model.pkl")
    predicted_score = round(model.predict(features)[0], 2)

    predicted_category = get_category_from_score(predicted_score)

    return predicted_score, predicted_category
