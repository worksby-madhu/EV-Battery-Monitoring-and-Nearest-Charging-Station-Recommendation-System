import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
import joblib

np.random.seed(42)

data_size = 2000

df = pd.DataFrame({
    "battery_soc": np.random.randint(5, 80, data_size),
    "battery_capacity": np.random.choice([40, 60, 80, 100], data_size),
    "station_power": np.random.choice([50, 80, 120, 150], data_size)
})

# simulate charging time
df["charging_time"] = ((100 - df["battery_soc"]) * df["battery_capacity"]) / df["station_power"]

X = df[["battery_soc", "battery_capacity", "station_power"]]
y = df["charging_time"]

model = RandomForestRegressor()
model.fit(X, y)

joblib.dump(model, "charging_model.pkl")

print("Charging time prediction model trained successfully!")