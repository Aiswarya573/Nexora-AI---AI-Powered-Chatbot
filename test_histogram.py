
import pandas as pd
import plotly.express as px

from app import generate_chart

df = pd.DataFrame({
    "Age": [25, 30, 35, 40, 45, 28, 32, 38, 42],
    "Salary": [20000, 30000, 40000, 50000, 60000,
               25000, 35000, 45000, 55000]
})

result = generate_chart(
    df=df,
    chart_type="histogram",
    x_column="Age",
    theme="dark"
)

print("HISTOGRAM TEST")
print("Success:", result["success"])

if result["success"]:
    print("Chart type:", result["chart_type"])
    print("X column:", result["x_column"])
    print("Chart generated successfully!")
else:
    print("Error:", result["error"])
