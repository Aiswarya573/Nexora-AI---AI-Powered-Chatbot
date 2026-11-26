
import pandas as pd

from data_analyzer import (
    analyze_column_types,
    recommend_charts
)

df = pd.DataFrame({
    "Age": [25, 30, 35, 40, 45],
    "Salary": [20000, 30000, 40000, 50000, 60000],
    "Department": ["HR", "IT", "IT", "Sales", "HR"],
    "Gender": ["Female", "Male", "Male", "Female", "Male"],
    "Attrition": ["Yes", "No", "No", "Yes", "No"]
})

print("COLUMN TYPES")
print(analyze_column_types(df))

print("\nCHART RECOMMENDATIONS")
for chart in recommend_charts(df):
    print(chart)
