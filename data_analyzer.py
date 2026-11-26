import os
import pandas as pd


def load_dataset(file_path):
    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".csv":
        df = pd.read_csv(file_path)
    elif extension in [".xlsx", ".xls"]:
        df = pd.read_excel(file_path)
    else:
        raise ValueError("Only CSV and Excel files are supported.")

    if df.empty:
        raise ValueError("The uploaded dataset is empty.")

    return df


def analyze_dataset(df):
    numerical_summary = df.describe().round(2).to_string()

    return {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "column_names": [str(column) for column in df.columns],
        "data_types": {
            str(column): str(dtype)
            for column, dtype in df.dtypes.items()
        },
        "missing_values": {
            str(column): int(value)
            for column, value in df.isnull().sum().items()
        },
        "numerical_summary": numerical_summary
    }


def answer_question(df, question):
    question = question.lower().strip()
    columns = {str(column).lower(): column for column in df.columns}

    if "total salary" in question:
        column = columns.get("salary")
        if column is not None:
            return f"Total salary: {df[column].sum()}"
        return "Salary column not found."

    if "average salary" in question:
        column = columns.get("salary")
        if column is not None:
            return f"Average salary: {df[column].mean():.2f}"
        return "Salary column not found."

    if "average age" in question:
        column = columns.get("age")
        if column is not None:
            return f"Average age: {df[column].mean():.2f}"
        return "Age column not found."

    if "number of employees" in question or "total employees" in question:
        return f"Total employees: {len(df)}"

    if "department" in question:
        column = columns.get("department")
        if column is not None:
            return str(df[column].value_counts().to_dict())
        return "Department column not found."

    if "missing values" in question:
        return str(df.isnull().sum().to_dict())

    if "columns" in question:
        return f"Dataset columns: {df.columns.tolist()}"

    if "rows" in question:
        return f"Total rows: {len(df)}"

    if "summary" in question:
        return df.describe(include="all").to_string()

    return (
        "Sorry, I cannot answer that question yet. Try asking about "
        "total salary, average age, employees, departments or missing values."
    )


def analyze_column_types(df):

    numerical_columns = df.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    date_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    return {
        "numerical_columns": numerical_columns,
        "categorical_columns": categorical_columns,
        "date_columns": date_columns
    }



def recommend_charts(df):

    recommendations = []

    column_types = analyze_column_types(df)

    numerical_columns = column_types["numerical_columns"]
    categorical_columns = column_types["categorical_columns"]
    date_columns = column_types["date_columns"]

    # 1. Bar Chart
    for category in categorical_columns[:3]:

        if df[category].nunique() > 1:

            for numerical in numerical_columns[:2]:

                recommendations.append({
                    "chart_type": "bar",
                    "reason": f"Compare {numerical} across different {category} groups.",
                    "x_column": category,
                    "y_column": numerical
                })

    # 2. Pie Chart
    for category in categorical_columns[:3]:

        if 2 <= df[category].nunique() <= 6:

            recommendations.append({
                "chart_type": "pie",
                "reason": f"Show the distribution of {category} categories.",
                "x_column": category,
                "y_column": None
            })

    # 3. Line Chart
    for date_column in date_columns[:2]:

        for numerical in numerical_columns[:2]:

            recommendations.append({
                "chart_type": "line",
                "reason": f"Show how {numerical} changes over time.",
                "x_column": date_column,
                "y_column": numerical
            })

    # 4. Scatter Chart
    if len(numerical_columns) >= 2:

        recommendations.append({
            "chart_type": "scatter",
            "reason": f"Explore the relationship between {numerical_columns[0]} and {numerical_columns[1]}.",
            "x_column": numerical_columns[0],
            "y_column": numerical_columns[1]
        })

    # 5. Histogram
    # Works even when the dataset has only one numerical column.
    for numerical in numerical_columns[:3]:

        recommendations.append({
            "chart_type": "histogram",
            "reason": f"Understand the distribution of {numerical} values.",
            "x_column": numerical,
            "y_column": None
        })

    return recommendations
