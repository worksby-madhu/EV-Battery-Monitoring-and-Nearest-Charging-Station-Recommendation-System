import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
import joblib

np.random.seed(42)

data_size = 2000

df = pd.DataFrame({
    "distance": np.random.uniform(0.5, 15, data_size),
    "queue": np.random.randint(0, 6, data_size),
    "slots": np.random.randint(1, 6, data_size),
    "power": np.random.choice([60, 80, 100, 120, 150], data_size),
    "battery": np.random.randint(5, 100, data_size),
    "route": np.random.uniform(1, 20, data_size)
})

df["selected"] = (
    (df["distance"] < 7) &
    (df["queue"] < 3) &
    (df["slots"] > 1)
).astype(int)

X = df.drop("selected", axis=1)
y = df["selected"]

model = RandomForestClassifier()
model.fit(X, y)

joblib.dump(model, "station_model.pkl")

print("Station Recommendation Model Trained Successfully!")