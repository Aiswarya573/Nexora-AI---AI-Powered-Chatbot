
import requests
import json

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"


def generate_ai_insights(df):
    """
    Generate AI-powered insights from an uploaded Pandas DataFrame.
    """

    if df is None or df.empty:
        return "The uploaded dataset is empty."

    try:
        # Basic dataset information
        rows, columns = df.shape

        column_names = list(df.columns)

        data_types = {
            column: str(dtype)
            for column, dtype in df.dtypes.items()
        }

        missing_values = {
            column: int(count)
            for column, count in df.isnull().sum().items()
        }

        numerical_columns = df.select_dtypes(
            include="number"
        )

        numerical_summary = (
            numerical_columns.describe().round(2).to_string()
            if not numerical_columns.empty
            else "No numerical columns found."
        )

        categorical_summary = {}

        for column in df.select_dtypes(
            include=["object", "category"]
        ).columns:

            categorical_summary[column] = (
                df[column]
                .value_counts()
                .head(5)
                .to_dict()
            )

        # Limit preview to avoid sending huge datasets to Ollama
        preview = df.head(10).to_string(index=False)

        dataset_context = f"""
DATASET INFORMATION

Total rows: {rows}
Total columns: {columns}

Column names:
{column_names}

Data types:
{json.dumps(data_types, indent=2)}

Missing values:
{json.dumps(missing_values, indent=2)}

Numerical summary:
{numerical_summary}

Categorical summary:
{json.dumps(categorical_summary, indent=2, default=str)}

First 10 rows:
{preview}
"""

        prompt = f"""
You are a professional data analyst.

Analyze the following dataset information and generate useful
business insights.

{dataset_context}

Provide your answer using these sections:

1. Dataset Overview
2. Important Observations
3. Numerical Insights
4. Data Quality Issues
5. Business Insights
6. Recommendations

Rules:
- Use only the information provided.
- Do not invent numbers or statistics.
- Clearly mention when information is unavailable.
- Use simple English.
- Keep the answer structured and easy to understand.
"""

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False
            },
            timeout=(10, 300)
        )

        response.raise_for_status()

        result = response.json()

        insights = result.get(
            "message", {}
        ).get("content", "")

        if not insights:
            return "Ollama did not generate any insights."

        return insights.strip()

    except requests.exceptions.ConnectionError:
        return (
            "Cannot connect to Ollama. "
            "Please make sure Ollama is running."
        )

    except requests.exceptions.Timeout:
        return "AI analysis timed out. Please try again."

    except Exception as error:
        return f"AI insights error: {str(error)}"
