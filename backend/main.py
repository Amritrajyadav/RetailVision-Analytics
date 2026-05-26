from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

app = FastAPI(title="Ultimate Enterprise Analytics API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA = "data/retail_sales_dataset.csv"

def df():
    return pd.read_csv(DATA)

@app.get("/")
def home():
    return {"message": "Ultimate Enterprise Analytics API Running"}

@app.get("/kpis")
def kpis():
    data = df()
    return {
        "total_sales": int(data["Sales"].sum()),
        "total_profit": int(data["Profit"].sum()),
        "orders": len(data),
        "customers": int(data["Customer_ID"].nunique())
    }

@app.get("/top-products")
def top_products():
    data = df()
    return data.groupby("Product")["Sales"].sum().sort_values(ascending=False).to_dict()

@app.get("/state-sales")
def state_sales():
    data = df()
    return data.groupby("State")["Sales"].sum().to_dict()
