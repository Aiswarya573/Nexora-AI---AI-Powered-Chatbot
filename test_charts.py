
import pandas as pd

from chart_generator import (
    generate_chart_recommendations,
    get_column_types,
    recommend_charts
)


import chart_generator
import inspect

print("\n========== DEBUG INFO ==========")

print("Imported file:", chart_generator.__file__)

print("\nActual function being used:")
print(inspect.getsource(chart_generator.get_column_types))


# ==========================================
# STEP 1: CREATE SAMPLE DATASET
# ==========================================

df = pd.DataFrame({

    "Department": [
        "HR", "IT", "Sales", "HR",
        "IT", "Sales", "HR", "IT"
    ],

    "Salary": [
        25000, 45000, 35000, 28000,
        50000, 38000, 30000, 48000
    ],

    "Experience": [
        1, 4, 3, 2, 5, 3, 2, 4
    ]

})


# ==========================================
# STEP 2: DISPLAY DATASET
# ==========================================

print("\n========== DATASET ==========")

print(df)


# ==========================================
# STEP 3: CHECK DATA TYPES
# ==========================================

print("\n========== DATA TYPES ==========")

print(df.dtypes)


# ==========================================
# STEP 4: IDENTIFY COLUMN TYPES
# ==========================================

print("\n========== COLUMN TYPES ==========")

categorical, numerical = get_column_types(df)

print("Categorical columns:", categorical)

print("Numerical columns:", numerical)


# ==========================================
# STEP 5: GENERATE RECOMMENDATIONS
# ==========================================

print("\n========== CHART RECOMMENDATIONS ==========")

recommendations = recommend_charts(df)

for item in recommendations:

    print("\nChart:", item["chart"])

    print("Reason:", item["reason"])

    print("X Axis:", item["x_axis"])

    print("Y Axis:", item["y_axis"])


# ==========================================
# STEP 6: GENERATE ACTUAL CHART PREVIEWS
# ==========================================

print("\n========== CHART PREVIEWS ==========")

result = generate_chart_recommendations(
    df,
    theme="dark"
)


if result["success"]:

    print("\nTotal Charts:", result["total_recommendations"])

    for chart in result["recommendations"]:

        print("\nChart:", chart["chart"])

        print("Reason:", chart["reason"])

        print("Success:", chart["success"])

        if chart["success"]:

            print("Chart JSON generated successfully!")

            print("JSON length:", len(chart["chart_data"]))

        else:

            print("Error:", chart["error"])

else:

    print("Error:", result["error"])


print("\n========== TEST COMPLETED ==========")
