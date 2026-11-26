
import pandas as pd

from data_analyzer import recommend_charts

data = {
    "Department": ["IT", "HR", "Sales", "IT", "HR"],
    "Salary": [25000, 30000, 28000, 35000, 32000],
    "Age": [25, 28, 26, 30, 29]
}

df = pd.DataFrame(data)

result = recommend_charts(df)

for item in result:
    print(item)
    print("----------------")
