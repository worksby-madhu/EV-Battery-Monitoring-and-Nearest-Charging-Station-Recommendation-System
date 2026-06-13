import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import joblib

np.random.seed(42)

data_size = 2000

df = pd.DataFrame({
    "current_battery": np.random.randint(20, 100, data_size),
    "route_distance": np.random.uniform(1, 30, data_size),
    "vehicle_efficiency": np.random.uniform(4, 7, data_size)
})

# simulate battery usage
df["battery_after_trip"] = df["current_battery"] - (df["route_distance"] / df["vehicle_efficiency"])

df["battery_after_trip"] = df["battery_after_trip"].clip(lower=0)

X = df[["current_battery", "route_distance", "vehicle_efficiency"]]
y = df["battery_after_trip"]

model = LinearRegression()
model.fit(X, y)

joblib.dump(model, "battery_model.pkl")

print("Battery prediction model trained successfully!")