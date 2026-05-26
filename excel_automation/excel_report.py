import pandas as pd

df = pd.read_csv("data/retail_sales_dataset.csv")
summary = df.groupby("Region", as_index=False).agg({"Sales":"sum", "Profit":"sum"})

with pd.ExcelWriter("excel_automation/automated_sales_report.xlsx") as writer:
    df.to_excel(writer, sheet_name="Raw Data", index=False)
    summary.to_excel(writer, sheet_name="Region Summary", index=False)

print("Excel report created.")
