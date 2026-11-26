
# ==========================================
# NEXORA AI - CHART GENERATOR
# DAY 21, 22 & 27
# ==========================================

import re
import pandas as pd
import plotly.express as px


# ==========================================
# HELPER: VALIDATE DATAFRAME
# ==========================================

def validate_dataframe(df):

    if df is None:
        raise ValueError("Please upload a dataset first.")

    if df.empty:
        raise ValueError("The uploaded dataset is empty.")

    if len(df.columns) == 0:
        raise ValueError("No columns found in the dataset.")


# ==========================================
# HELPER: GET COLUMN TYPES
# ==========================================

def get_column_types(df):

    categorical_columns = [
        col for col in df.columns
        if (
            pd.api.types.is_object_dtype(df[col])
            or isinstance(df[col].dtype, pd.CategoricalDtype)
            or pd.api.types.is_bool_dtype(df[col])
        )
    ]

    numerical_columns = [
        col for col in df.columns
        if (
            pd.api.types.is_numeric_dtype(df[col])
            and not pd.api.types.is_bool_dtype(df[col])
        )
    ]

    return categorical_columns, numerical_columns


# ==========================================
# HELPER: GENERATE CHART
# DAY 21 + DAY 27
# ==========================================

def generate_chart(
    df,
    chart_type,
    x_column,
    y_column=None,
    theme="dark"
):

    try:

        validate_dataframe(df)

        chart_type = str(chart_type).lower().strip()

        supported_charts = [
            "bar",
            "line",
            "scatter",
            "pie",
            "histogram"
        ]

        if chart_type not in supported_charts:

            return {
                "success": False,
                "error": "Unsupported chart type."
            }

        if x_column not in df.columns:

            return {
                "success": False,
                "error": f"Column '{x_column}' not found."
            }

        if y_column is not None and y_column not in df.columns:

            return {
                "success": False,
                "error": f"Column '{y_column}' not found."
            }

        # =====================================
        # PREPARE DATA
        # =====================================

        if chart_type == "histogram":

            if not pd.api.types.is_numeric_dtype(df[x_column]):

                return {
                    "success": False,
                    "error": "Histogram requires a numerical column."
                }

            chart_df = df[[x_column]].dropna()

            if chart_df.empty:

                return {
                    "success": False,
                    "error": "No valid numerical data available."
                }

            fig = px.histogram(
                chart_df,
                x=x_column,
                title=f"Distribution of {x_column}",
                template="plotly_dark" if theme == "dark" else "plotly_white"
            )

        elif chart_type == "pie":

            if y_column:

                if not pd.api.types.is_numeric_dtype(df[y_column]):

                    return {
                        "success": False,
                        "error": "Pie chart values must be numerical."
                    }

                chart_df = df[[x_column, y_column]].dropna()

            else:

                chart_df = (
                    df[x_column]
                    .dropna()
                    .value_counts()
                    .rename_axis(x_column)
                    .reset_index(name="Count")
                )

                y_column = "Count"

            if chart_df.empty:

                return {
                    "success": False,
                    "error": "No valid data available."
                }

            fig = px.pie(
                chart_df,
                names=x_column,
                values=y_column,
                title=f"{y_column} Distribution",
                template="plotly_dark" if theme == "dark" else "plotly_white"
            )

        else:

            if y_column is None:

                chart_df = (
                    df[x_column]
                    .dropna()
                    .value_counts()
                    .rename_axis(x_column)
                    .reset_index(name="Count")
                )

                y_column = "Count"

            else:

                if not pd.api.types.is_numeric_dtype(df[y_column]):

                    return {
                        "success": False,
                        "error": "Y column must contain numerical values."
                    }

                chart_df = df[[x_column, y_column]].dropna()

            if chart_df.empty:

                return {
                    "success": False,
                    "error": "No valid data available."
                }

            # =================================
            # CREATE CHART
            # =================================

            template = (
                "plotly_dark"
                if theme == "dark"
                else "plotly_white"
            )

            if chart_type == "bar":

                fig = px.bar(
                    chart_df,
                    x=x_column,
                    y=y_column,
                    title=f"{y_column} by {x_column}",
                    template=template
                )

            elif chart_type == "line":

                fig = px.line(
                    chart_df,
                    x=x_column,
                    y=y_column,
                    title=f"{y_column} Trend",
                    markers=True,
                    template=template
                )

            elif chart_type == "scatter":

                if y_column == "Count":

                    return {
                        "success": False,
                        "error": "Scatter chart requires two numerical columns."
                    }

                fig = px.scatter(
                    chart_df,
                    x=x_column,
                    y=y_column,
                    title=f"{y_column} vs {x_column}",
                    template=template
                )

        # =====================================
        # IMPROVE LAYOUT
        # =====================================

        fig.update_layout(
            autosize=True,
            margin=dict(
                l=40,
                r=30,
                t=60,
                b=50
            ),
            font=dict(size=12)
        )

        # =====================================
        # CONVERT TO JSON
        # =====================================

        chart_json = fig.to_json()

        return {
            "success": True,
            "chart_type": chart_type,
            "x_column": str(x_column),
            "y_column": str(y_column) if y_column else None,
            "chart": chart_json
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }


# ==========================================
# DAY 22: IDENTIFY COLUMNS IN QUESTION
# ==========================================

def identify_columns(df, question):

    question_lower = question.lower()

    matched_columns = []

    for col in df.columns:

        column_name = str(col).lower().strip()

        if not column_name:
            continue

        pattern = (
            r"(?<![a-zA-Z0-9_])"
            + re.escape(column_name)
            + r"(?![a-zA-Z0-9_])"
        )

        if re.search(pattern, question_lower):

            matched_columns.append(col)

    return matched_columns


# ==========================================
# DAY 22: AI CHART GENERATION
# ==========================================

def generate_chart_from_question(
    df,
    question,
    theme="dark"
):

    try:

        validate_dataframe(df)

        question = str(question).strip()

        if not question:

            return {
                "success": False,
                "error": "Please enter a chart question."
            }

        question_lower = question.lower()

        categorical_columns, numerical_columns = (
            get_column_types(df)
        )

        matched_columns = identify_columns(
            df,
            question
        )

        has_grouping_intent = bool(
            re.search(
                r"\b(by|per|across)\b",
                question_lower
            )
        )

        matched_categories = [
            col for col in matched_columns
            if col in categorical_columns
        ]

        if has_grouping_intent and not matched_categories:

            return {
                "success": False,
                "error": "Please mention a valid category column."
            }

        x_column = None
        y_column = None

        if matched_categories:

            x_column = matched_categories[0]

        elif categorical_columns:

            x_column = categorical_columns[0]

        matched_numerical = [
            col for col in matched_columns
            if col in numerical_columns
        ]

        if matched_numerical:

            y_column = matched_numerical[0]

        elif numerical_columns:

            y_column = numerical_columns[0]

        if x_column is None and numerical_columns:

            if len(numerical_columns) >= 2:

                x_column = numerical_columns[0]
                y_column = numerical_columns[1]

            else:

                return {
                    "success": False,
                    "error": "A suitable X column could not be identified."
                }

        if x_column is None:

            return {
                "success": False,
                "error": "No suitable chart columns found."
            }

        # =====================================
        # DETECT CHART TYPE
        # =====================================

        if any(
            word in question_lower
            for word in [
                "histogram",
                "frequency distribution"
            ]
        ):

            chart_type = "histogram"

            if matched_numerical:
                x_column = matched_numerical[0]

            elif numerical_columns:
                x_column = numerical_columns[0]

            else:
                return {
                    "success": False,
                    "error": "Histogram requires a numerical column."
                }

            y_column = None

        elif any(
            word in question_lower
            for word in [
                "pie",
                "distribution",
                "proportion",
                "percentage"
            ]
        ):

            chart_type = "pie"

        elif any(
            word in question_lower
            for word in [
                "scatter",
                "relationship",
                "correlation"
            ]
        ):

            chart_type = "scatter"

        elif any(
            word in question_lower
            for word in [
                "trend",
                "over time",
                "growth",
                "monthly",
                "yearly"
            ]
        ):

            chart_type = "line"

        else:

            chart_type = "bar"

        # =====================================
        # GENERATE CHART
        # =====================================

        result = generate_chart(
            df,
            chart_type,
            x_column,
            y_column,
            theme
        )

        if not result.get("success"):

            return result

        result["question"] = question

        return result

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }


# ==========================================
# DAY 22: CHART RECOMMENDATIONS
# ==========================================

def recommend_charts(df):

    validate_dataframe(df)

    recommendations = []

    categorical_columns, numerical_columns = (
        get_column_types(df)
    )

    # 1. BAR CHART

    if categorical_columns and numerical_columns:

        recommendations.append({
            "chart": "Bar Chart",
            "chart_type": "bar",
            "reason": "Compare numerical values across categories.",
            "x_axis": str(categorical_columns[0]),
            "y_axis": str(numerical_columns[0])
        })

    # 2. PIE CHART

    for col in categorical_columns:

        unique_count = df[col].nunique()

        if 1 < unique_count <= 6:

            recommendations.append({
                "chart": "Pie Chart",
                "chart_type": "pie",
                "reason": "Show the distribution of categories.",
                "x_axis": str(col),
                "y_axis": None
            })

            break

    # 3. SCATTER CHART

    if len(numerical_columns) >= 2:

        recommendations.append({
            "chart": "Scatter Chart",
            "chart_type": "scatter",
            "reason": "Explore relationships between numerical columns.",
            "x_axis": str(numerical_columns[0]),
            "y_axis": str(numerical_columns[1])
        })

    # 4. HISTOGRAM

    if numerical_columns:

        recommendations.append({
            "chart": "Histogram",
            "chart_type": "histogram",
            "reason": "Understand the distribution of numerical values.",
            "x_axis": str(numerical_columns[0]),
            "y_axis": None
        })

    return recommendations


# ==========================================
# DAY 27: GENERATE ACTUAL CHART PREVIEWS
# ==========================================

def generate_chart_recommendations(
    df,
    theme="dark"
):

    try:

        validate_dataframe(df)

        recommendations = recommend_charts(df)

        chart_previews = []

        for recommendation in recommendations:

            result = generate_chart(
                df=df,
                chart_type=recommendation["chart_type"],
                x_column=recommendation["x_axis"],
                y_column=recommendation["y_axis"],
                theme=theme
            )

            chart_previews.append({

                "chart": recommendation["chart"],

                "chart_type": recommendation["chart_type"],

                "reason": recommendation["reason"],

                "x_axis": recommendation["x_axis"],

                "y_axis": recommendation["y_axis"],

                "success": result.get("success", False),

                "chart_data": result.get("chart"),

                "error": result.get("error")

            })

        return {
            "success": True,
            "total_recommendations": len(chart_previews),
            "recommendations": chart_previews
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }
