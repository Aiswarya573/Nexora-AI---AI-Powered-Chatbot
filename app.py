from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Border,
    Side,
    Alignment
)
from io import BytesIO
from openpyxl.formatting.rule import CellIsRule

from openpyxl.utils import get_column_letter
from flask import send_file
from flask import (
    Flask, render_template, request,
    jsonify, Response, stream_with_context
)
from openpyxl.chart import BarChart, LineChart, Reference
import pandas as pd
from pypdf import PdfReader
from io import BytesIO
from werkzeug.utils import secure_filename

import requests
import json
import os
import glob

import database

from data_analyzer import (
    load_dataset,
    analyze_dataset,
    answer_question,
    recommend_charts
)

from semantic_search import (
    retrieve_relevant_chunks,
    build_context
)

from ai_insights import generate_ai_insights
from chart_generator import (
    generate_chart,
    generate_chart_from_question,
    generate_chart_recommendations
)


app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

# =====================================
# CONFIGURATION
# =====================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2:3b"

MAX_PDF_PAGES = 100
MAX_EXTRACTED_CHARACTERS = 200000

BASE_FOLDER = app.root_path

PDF_FOLDER = os.path.join(BASE_FOLDER, "uploads", "pdfs")
DATASET_FOLDER = os.path.join(BASE_FOLDER, "uploads", "datasets")

os.makedirs(PDF_FOLDER, exist_ok=True)
os.makedirs(DATASET_FOLDER, exist_ok=True)

ALLOWED_DATA_EXTENSIONS = {".csv", ".xlsx", ".xls"}

database.create_tables()


# =====================================
# HELPER FUNCTIONS
# =====================================

def generate_chat_title(message):

    title = " ".join(message.strip().split())

    if len(title) > 35:
        title = title[:35].rsplit(" ", 1)[0] + "..."

    return title or "New Chat"


def valid_chat_id(chat_id):

    try:
        chat_id = int(chat_id)

        chats = database.get_all_chats()

        return any(int(chat["id"]) == chat_id for chat in chats)

    except (ValueError, TypeError):
        return False


def get_pdf_path(chat_id):

    path = os.path.join(PDF_FOLDER, f"{chat_id}.pdf")

    return path if os.path.isfile(path) else None


def get_dataset_path(chat_id):

    pattern = os.path.join(DATASET_FOLDER, f"{chat_id}_*")

    files = glob.glob(pattern)

    return files[0] if files else None


def extract_pdf_text(file_path):

    reader = PdfReader(file_path)

    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError("PDF exceeds the 100-page limit.")

    text = []

    total_characters = 0

    for page in reader.pages:

        page_text = page.extract_text() or ""

        remaining = MAX_EXTRACTED_CHARACTERS - total_characters

        if remaining <= 0:
            break

        page_text = page_text[:remaining]

        text.append(page_text)

        total_characters += len(page_text)

    return "\n".join(text)


def get_dataset_summary(chat_id):

    path = get_dataset_path(chat_id)

    if not path:
        return None

    df = load_dataset(path)

    analysis = analyze_dataset(df)

    return analysis


def ndjson(data):

    return json.dumps(data, ensure_ascii=False) + "\n"


# =====================================
# HOME
# =====================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================
# CHAT HISTORY
# =====================================

@app.route("/chats", methods=["GET"])
def get_chats():

    return jsonify({
        "chats": database.get_all_chats()
    })


@app.route("/new-chat", methods=["POST"])
def new_chat():

    chat_id = database.create_chat("New Chat")

    return jsonify({
        "success": True,
        "chat_id": chat_id,
        "title": "New Chat"
    })


@app.route("/load-chat/<int:chat_id>", methods=["GET"])
def load_chat(chat_id):

    if not valid_chat_id(chat_id):
        return jsonify({"error": "Chat not found"}), 404

    messages = database.get_messages(chat_id)

    return jsonify({
        "chat_id": chat_id,
        "messages": messages
    })


@app.route("/rename-chat/<int:chat_id>", methods=["POST"])
def rename_chat(chat_id):

    if not valid_chat_id(chat_id):
        return jsonify({"error": "Chat not found"}), 404

    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()

    if not title:
        return jsonify({"error": "Title is required"}), 400

    database.update_chat_title(chat_id, title[:100])

    return jsonify({"success": True})


@app.route("/delete-chat/<int:chat_id>", methods=["POST"])
def delete_chat(chat_id):

    if not valid_chat_id(chat_id):
        return jsonify({"error": "Chat not found"}), 404

    database.delete_chat(chat_id)

    pdf_path = os.path.join(PDF_FOLDER, f"{chat_id}.pdf")

    if os.path.exists(pdf_path):
        os.remove(pdf_path)

    for path in glob.glob(
        os.path.join(DATASET_FOLDER, f"{chat_id}_*")
    ):
        os.remove(path)

    return jsonify({"success": True})


# =====================================
# PDF UPLOAD
# =====================================

@app.route("/upload-pdf", methods=["POST"])
def upload_pdf():

    chat_id = request.form.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({"error": "Create a chat first."}), 400

    file = request.files.get("file")

    if not file or not file.filename:
        return jsonify({"error": "Please select a PDF."}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are supported."}), 400

    filename = secure_filename(file.filename)

    path = os.path.join(PDF_FOLDER, f"{chat_id}.pdf")

    try:

        content = file.read()

        reader = PdfReader(BytesIO(content))

        if len(reader.pages) > MAX_PDF_PAGES:
            return jsonify({
                "error": "PDF exceeds the 100-page limit."
            }), 400

        with open(path, "wb") as output:
            output.write(content)

        text = extract_pdf_text(path)

        if not text.strip():
            os.remove(path)

            return jsonify({
                "error": "No readable text found in this PDF."
            }), 400

        return jsonify({
            "success": True,
            "filename": filename,
            "pages": len(reader.pages),
            "message": "PDF uploaded successfully."
        })

    except Exception as error:

        if os.path.exists(path):
            os.remove(path)

        return jsonify({"error": str(error)}), 400


@app.route("/pdf-status/<int:chat_id>", methods=["GET"])
def pdf_status(chat_id):

    if not valid_chat_id(chat_id):
        return jsonify({"error": "Chat not found"}), 404

    path = get_pdf_path(chat_id)

    return jsonify({
        "uploaded": bool(path),
        "filename": os.path.basename(path) if path else None
    })


@app.route("/remove-pdf", methods=["POST"])
def remove_pdf():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({"error": "Invalid chat."}), 400

    path = get_pdf_path(int(chat_id))

    if path:
        os.remove(path)

    return jsonify({"success": True})


# =====================================
# DATASET UPLOAD
# =====================================

@app.route("/upload-dataset", methods=["POST"])
def upload_dataset():

    chat_id = request.form.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "error": "Create a chat first."
        }), 400

    file = request.files.get("file")

    if not file or not file.filename:
        return jsonify({
            "error": "Please select a dataset."
        }), 400

    filename = secure_filename(file.filename)

    extension = os.path.splitext(filename)[1].lower()

    if extension not in ALLOWED_DATA_EXTENSIONS:
        return jsonify({
            "error": "Upload CSV or Excel files only."
        }), 400

    # Remove previous dataset
    for old_path in glob.glob(
        os.path.join(DATASET_FOLDER, f"{chat_id}_*")
    ):
        os.remove(old_path)

    path = os.path.join(
        DATASET_FOLDER,
        f"{chat_id}_{filename}"
    )

    try:

        file.save(path)

        # Load dataset
        df = load_dataset(path)

        # Existing dataset analysis
        analysis = analyze_dataset(df)

        # Day 19: AI-powered insights
        insights = generate_ai_insights(df)

        return jsonify({
            "success": True,
            "filename": filename,
            "analysis": analysis,
            "insights": insights,
            "message": "Dataset uploaded successfully."
        })

    except Exception as error:

        if os.path.exists(path):
            os.remove(path)

        return jsonify({
            "error": str(error)
        }), 400

@app.route("/analyze-dataset", methods=["GET"])
def analyze_uploaded_dataset():

    chat_id = request.args.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({"error": "Invalid chat."}), 400

    try:

        analysis = get_dataset_summary(int(chat_id))

        if analysis is None:
            return jsonify({"error": "No dataset uploaded."}), 404

        return jsonify({
            "success": True,
            "analysis": analysis
        })

    except Exception as error:

        return jsonify({"error": str(error)}), 400


@app.route("/remove-dataset", methods=["POST"])
def remove_dataset():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({"error": "Invalid chat."}), 400

    for path in glob.glob(
        os.path.join(DATASET_FOLDER, f"{chat_id}_*")
    ):
        os.remove(path)

    return jsonify({"success": True})


# =====================================
# DATASET QUESTION ANSWERING
# =====================================

@app.route("/dataset-question", methods=["POST"])
def dataset_question():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")

    question = str(data.get("question", "")).strip()

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({"error": "Invalid chat."}), 400

    if not question:
        return jsonify({"error": "Enter a question."}), 400

    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({"error": "Upload a dataset first."}), 404

    try:

        df = load_dataset(path)

        result = answer_question(df, question)

        return jsonify({
            "success": True,
            "answer": result
        })

    except Exception as error:

        return jsonify({"error": str(error)}), 400

@app.route("/dataset-insights", methods=["POST"])
def dataset_insights():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")

    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "error": "Invalid chat."
        }), 400

    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({
            "error": "Upload a dataset first."
        }), 404

    try:

        df = load_dataset(path)

        insights = generate_ai_insights(df)

        return jsonify({
            "success": True,
            "insights": insights
        })

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 400


# =====================================
# MAIN AI CHAT
# =====================================

@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()

    chat_id = data.get("chat_id")

    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    # Create a chat if no chat ID is supplied.
    if not chat_id:

        chat_id = database.create_chat(
            generate_chat_title(message)
        )

    elif not valid_chat_id(chat_id):

        return jsonify({"error": "Invalid chat."}), 404

    chat_id = int(chat_id)

    messages = database.get_messages(chat_id)

    # Update title for a new conversation.
    if not messages:

        database.update_chat_title(
            chat_id,
            generate_chat_title(message)
        )

    database.save_message(chat_id, "user", message)

    history = database.get_messages(chat_id)

    system_prompt = (
        "You are Nexora AI, a helpful personal AI assistant. "
        "Give clear, accurate and friendly answers."
    )

    # Add PDF context.
    pdf_path = get_pdf_path(chat_id)

    if pdf_path:

        try:

            pdf_text = extract_pdf_text(pdf_path)

            system_prompt += (
                "\n\nPDF DOCUMENT CONTEXT:\n"
                + pdf_text
                + "\nAnswer questions using this document "
                "when relevant. If the answer is not present, "
                "say so clearly."
            )

        except Exception:
            pass

    # Add dataset context.
    dataset_path = get_dataset_path(chat_id)

    if dataset_path:

        try:

            df = load_dataset(dataset_path)

            analysis = analyze_dataset(df)

            system_prompt += (
                "\n\nUPLOADED DATASET INFORMATION:\n"
                + json.dumps(analysis, ensure_ascii=False, default=str)
                + "\nUse this dataset information when answering "
                "the user's data-related questions. "
                "Do not invent statistics."
            )

        except Exception:
            pass

    ollama_messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    for item in history:

        if item.get("role") in ("user", "assistant"):

            ollama_messages.append({
                "role": item["role"],
                "content": item["content"]
            })

    def generate():

        assistant_response = ""

        try:

            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": MODEL,
                    "messages": ollama_messages,
                    "stream": True
                },
                stream=True,
                timeout=(10, 300)
            )

            response.raise_for_status()

            for line in response.iter_lines():

                if not line:
                    continue

                result = json.loads(line)

                if result.get("error"):
                    raise RuntimeError(result["error"])

                token = result.get(
                    "message", {}
                ).get("content", "")

                if token:

                    assistant_response += token

                    yield ndjson({
                        "token": token
                    })

                if result.get("done"):
                    break

            if assistant_response:
                database.save_message(
                    chat_id,
                    "assistant",
                    assistant_response
                )

            yield ndjson({
                "done": True,
                "chat_id": chat_id
            })

        except Exception as error:

            yield ndjson({
                "error": str(error)
            })

    return Response(
        stream_with_context(generate()),
        content_type="application/x-ndjson"
    )


# =====================================
# DAY 21: DATASET CHART GENERATION
# =====================================

@app.route("/generate-chart", methods=["POST"])
def generate_dataset_chart():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")
    chart_type = str(data.get("chart_type", "")).lower().strip()
    x_column = data.get("x_column")
    y_column = data.get("y_column")

    # Validate chat
    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "error": "Invalid chat."
        }), 400

    # Validate chart inputs
    if not chart_type or not x_column:
        return jsonify({
            "error": "Chart type and X column are required."
        }), 400

    if chart_type not in (
    "bar",
    "line",
    "scatter",
    "pie",
    "histogram"
    ):
        return jsonify({
            "error": "Unsupported chart type."
        }), 400

    if not isinstance(x_column, str):
        return jsonify({
            "error": "Invalid X column."
        }), 400

    if y_column is not None and not isinstance(y_column, str):
        return jsonify({
            "error": "Invalid Y column."
        }), 400

    # Find uploaded dataset for this chat
    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({
            "error": "Upload a dataset first."
        }), 404

    try:

        # Load dataset
        df = load_dataset(path)

        # Generate interactive chart
        result = generate_chart(
            df,
            chart_type,
            x_column,
            y_column
        )

        if result.get("error"):
            return jsonify(result), 400

        return jsonify({
            "success": True,
            "chart": result["chart"],
            "message": "Chart generated successfully."
        })

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 400
    # =====================================
    # DAY 22: AI CHART GENERATION
    # =====================================

@app.route("/generate-chart-from-question", methods=["POST"])
def generate_chart_from_question_route():

    data = request.get_json(silent=True) or {}

    chat_id = data.get("chat_id")
    question = data.get("question", "").strip()

    # Validate chat
    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "success": False,
            "error": "Invalid chat."
        }), 400

    # Validate question
    if not question:
        return jsonify({
            "success": False,
            "error": "Please enter a chart question."
        }), 400

    # Find dataset for this chat
    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({
            "success": False,
            "error": "Please upload a dataset first."
        }), 404

    try:

        # Load uploaded dataset
        df = load_dataset(path)

        # Generate chart from natural language question
        result = generate_chart_from_question(
            df,
            question
        )

        if result.get("error"):
            return jsonify({
                "success": False,
                "error": result["error"]
            }), 400

        return jsonify({
            "success": True,
            "chart": result["chart"],
            "chart_type": result.get("chart_type"),
            "x_column": result.get("x_column"),
            "y_column": result.get("y_column"),
            "message": "AI chart generated successfully."
        })

    except Exception as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500
    # =====================================
    # DAY 23: AUTOMATIC CHART RECOMMENDATION
    # =====================================

@app.route("/recommend-charts", methods=["GET"])
def recommend_dataset_charts():

    chat_id = request.args.get("chat_id")

    # Validate chat
    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "success": False,
            "error": "Invalid chat."
        }), 400

    # Find uploaded dataset
    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({
            "success": False,
            "error": "Please upload a dataset first."
        }), 404

    try:

        # Load dataset
        df = load_dataset(path)

        # Generate automatic recommendations
        recommendations = recommend_charts(df)

        return jsonify({
            "success": True,
            "recommendations": recommendations,
            "message": "Chart recommendations generated successfully."
        })

    except Exception as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500


# =====================================
# DAY 28: AUTOMATIC CHART PREVIEWS
# =====================================

@app.route("/chart-previews", methods=["GET"])
def get_chart_previews():

    chat_id = request.args.get("chat_id")
    theme = request.args.get("theme", "dark")

    # Validate chat
    if not chat_id or not valid_chat_id(chat_id):
        return jsonify({
            "success": False,
            "error": "Invalid chat."
        }), 400

    if theme not in ("dark", "light"):
        return jsonify({
            "success": False,
            "error": "Invalid chart theme."
        }), 400

    # Find uploaded dataset
    path = get_dataset_path(int(chat_id))

    if not path:
        return jsonify({
            "success": False,
            "error": "Please upload a dataset first."
        }), 404

    try:
        # Load dataset
        df = load_dataset(path)

        # Generate recommended charts with previews
        result = generate_chart_recommendations(
            df,
            theme=theme
        )

        if not result.get("success"):
            return jsonify(result), 400

        return jsonify({
            "success": True,
            "total_recommendations": result[
                "total_recommendations"
            ],
            "recommendations": result[
                "recommendations"
            ],
            "message": "Chart previews generated successfully."
        })

    except Exception as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

    # =====================================
    # DAY 34: EXCEL ANALYTICS EXPORT
    # =====================================
@app.route("/export-analytics-excel", methods=["GET"])
def export_analytics_excel():

    chat_id = request.args.get("chat_id")

    try:
        # 1. Validate chat
        if not chat_id or not valid_chat_id(chat_id):
            return jsonify({
                "success": False,
                "error": "Invalid chat."
            }), 400

        # 2. Get uploaded dataset
        dataset_path = get_dataset_path(chat_id)

        if not dataset_path:
            return jsonify({
                "success": False,
                "error": "No dataset found. Please upload a dataset."
            }), 404

        df = load_dataset(dataset_path)

        if df is None or df.empty:
            return jsonify({
                "success": False,
                "error": "Dataset is empty."
            }), 400

        # 3. Identify numeric columns
        numeric_df = df.select_dtypes(include="number")

        total_rows = len(df)
        total_columns = len(df.columns)
        numeric_columns = len(numeric_df.columns)
        categorical_columns = total_columns - numeric_columns

        missing_cells = int(df.isna().sum().sum())
        duplicate_rows = int(df.duplicated(keep=False).sum())

        # 4. Create Data Quality report
        quality_records = []

        for column in df.columns:

            missing_count = int(df[column].isna().sum())

            missing_percentage = (
                (missing_count / total_rows) * 100
                if total_rows > 0 else 0
            )

            quality_records.append({
                "Column Name": str(column),
                "Data Type": str(df[column].dtype),
                "Missing Values": missing_count,
                "Missing Percentage": missing_percentage,
                "Unique Values": int(df[column].nunique(dropna=True))
            })

        quality_df = pd.DataFrame(quality_records)

        # 5. Create Numerical Analysis report
        numerical_records = []

        for column in numeric_df.columns:

            series = numeric_df[column]

            numerical_records.append({
                "Column Name": str(column),
                "Count": int(series.count()),
                "Mean": series.mean(),
                "Median": series.median(),
                "Standard Deviation": series.std(),
                "Minimum": series.min(),
                "Maximum": series.max()
            })

        numerical_df_report = pd.DataFrame(numerical_records)

        # 6. Prepare chart data
        chart_records = []

        for column in numeric_df.columns:

            mean_value = numeric_df[column].mean()

            if pd.notna(mean_value):
                chart_records.append({
                    "Metric": str(column),
                    "Mean": float(mean_value)
                })

        chart_df = pd.DataFrame(
            chart_records,
            columns=["Metric", "Mean"]
        )

        # 7. Create Excel workbook
        output = BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:

            # Original dataset
            df.to_excel(
                writer,
                sheet_name="Original Dataset",
                index=False
            )

            # Data quality
            quality_df.to_excel(
                writer,
                sheet_name="Data Quality",
                index=False
            )

            # Numerical analysis
            numerical_df_report.to_excel(
                writer,
                sheet_name="Numerical Analysis",
                index=False
            )

            # Chart data
            chart_df.to_excel(
                writer,
                sheet_name="Charts",
                index=False
            )

            # Create Summary sheet
            workbook = writer.book
            summary = workbook.create_sheet("Summary", 0)

            summary.merge_cells("A1:D1")
            summary["A1"] = "NEXORA AI - DATA ANALYTICS REPORT"

            summary["A3"] = "DATASET OVERVIEW"
            summary["A4"] = "Total Rows"
            summary["B4"] = total_rows

            summary["A5"] = "Total Columns"
            summary["B5"] = total_columns

            summary["A6"] = "Numerical Columns"
            summary["B6"] = numeric_columns

            summary["A7"] = "Categorical Columns"
            summary["B7"] = categorical_columns

            summary["A9"] = "DATA QUALITY OVERVIEW"
            summary["A10"] = "Total Missing Cells"
            summary["B10"] = missing_cells

            summary["A11"] = "Duplicate Records"
            summary["B11"] = duplicate_rows

            summary["A12"] = "Missing Data Percentage"
            summary["B12"] = (
                (missing_cells / (total_rows * total_columns)) * 100
                if total_rows * total_columns > 0 else 0
            )

            summary["B12"].number_format = "0.00%"

            summary["A14"] = "Generated By"
            summary["B14"] = "Nexora AI"

            # 8. Professional Excel styling
            header_fill = PatternFill(
                fill_type="solid",
                fgColor="1F4E78"
            )

            header_font = Font(
                bold=True,
                color="FFFFFF",
                size=11
            )

            title_fill = PatternFill(
                fill_type="solid",
                fgColor="17365D"
            )

            title_font = Font(
                bold=True,
                color="FFFFFF",
                size=16
            )

            section_fill = PatternFill(
                fill_type="solid",
                fgColor="D9EAF7"
            )

            section_font = Font(
                bold=True,
                color="17365D",
                size=12
            )

            thin_border = Border(
                left=Side(style="thin", color="D9E1F2"),
                right=Side(style="thin", color="D9E1F2"),
                top=Side(style="thin", color="D9E1F2"),
                bottom=Side(style="thin", color="D9E1F2")
            )

            duplicate_fill = PatternFill(
                fill_type="solid",
                fgColor="FCE4D6"
            )

            missing_fill = PatternFill(
                fill_type="solid",
                fgColor="FFF2CC"
            )

            # Style all data sheet headers
            for sheet_name in [
                "Original Dataset",
                "Data Quality",
                "Numerical Analysis",
                "Charts"
            ]:

                ws = workbook[sheet_name]

                ws.freeze_panes = "A2"
                ws.sheet_view.showGridLines = False

                for cell in ws[1]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(
                        horizontal="center",
                        vertical="center"
                    )
                    cell.border = thin_border

                ws.row_dimensions[1].height = 25

                # Adjust column widths
                for column_cells in ws.columns:

                    column_letter = get_column_letter(
                        column_cells[0].column
                    )

                    max_length = 0

                    for cell in column_cells:
                        if cell.value is not None:
                            max_length = max(
                                max_length,
                                len(str(cell.value))
                            )

                    ws.column_dimensions[column_letter].width = min(
                        max(max_length + 3, 12),
                        35
                    )

            # 9. Highlight missing cells in original dataset
            original_ws = workbook["Original Dataset"]

            for row_index in range(2, total_rows + 2):

                for column_index in range(1, total_columns + 1):

                    if pd.isna(
                        df.iloc[row_index - 2, column_index - 1]
                    ):
                        original_ws.cell(
                            row=row_index,
                            column=column_index
                        ).fill = missing_fill

            # 10. Highlight duplicate records
            duplicate_mask = df.duplicated(keep=False)

            for row_index, is_duplicate in enumerate(
                duplicate_mask,
                start=2
            ):

                if is_duplicate:

                    for column_index in range(1, total_columns + 1):

                        original_ws.cell(
                            row=row_index,
                            column=column_index
                        ).fill = duplicate_fill

            # Add filters
            if total_rows > 0:
                original_ws.auto_filter.ref = (
                    original_ws.dimensions
                )

            workbook["Data Quality"].auto_filter.ref = (
                workbook["Data Quality"].dimensions
            )

            workbook["Numerical Analysis"].auto_filter.ref = (
                workbook["Numerical Analysis"].dimensions
            )

            # 11. Conditional formatting for missing percentages
            quality_ws = workbook["Data Quality"]

            missing_percentage_column = 4

            quality_ws.conditional_formatting.add(
                f"D2:D{len(quality_df) + 1}",
                CellIsRule(
                    operator="greaterThan",
                    formula=["0"],
                    fill=missing_fill
                )
            )

            # Format missing percentages
            for row in range(2, len(quality_df) + 2):
                quality_ws.cell(
                    row=row,
                    column=missing_percentage_column
                ).number_format = '0.00"%"'

            # Format numerical values
            numerical_ws = workbook["Numerical Analysis"]

            for row in numerical_ws.iter_rows(
                min_row=2,
                min_col=3
            ):
                for cell in row:
                    cell.number_format = "#,##0.00"

            # 12. Add Excel bar chart
            charts_ws = workbook["Charts"]

            if len(chart_df) > 0:

                chart = BarChart()

                chart.type = "bar"
                chart.style = 10
                chart.title = "Average Values by Column"
                chart.y_axis.title = "Columns"
                chart.x_axis.title = "Average"
                chart.height = 9
                chart.width = 18

                data = Reference(
                    charts_ws,
                    min_col=2,
                    min_row=1,
                    max_row=len(chart_df) + 1
                )

                categories = Reference(
                    charts_ws,
                    min_col=1,
                    min_row=2,
                    max_row=len(chart_df) + 1
                )

                chart.add_data(data, titles_from_data=True)
                chart.set_categories(categories)

                charts_ws.add_chart(chart, "D2")

            else:
                charts_ws["D2"] = (
                    "No numerical columns available for chart."
                )

            # 13. Style Summary sheet
            summary.sheet_view.showGridLines = False

            summary["A1"].fill = title_fill
            summary["A1"].font = title_font
            summary["A1"].alignment = Alignment(
                horizontal="center",
                vertical="center"
            )

            summary.row_dimensions[1].height = 35

            for row_number in [3, 9]:

                cell = summary.cell(
                    row=row_number,
                    column=1
                )

                cell.fill = section_fill
                cell.font = section_font

            for row in [4, 5, 6, 7, 10, 11, 12, 14]:

                for column in [1, 2]:

                    summary.cell(
                        row=row,
                        column=column
                    ).border = thin_border

            summary.column_dimensions["A"].width = 32
            summary.column_dimensions["B"].width = 22
            summary.column_dimensions["C"].width = 18
            summary.column_dimensions["D"].width = 18

        # 14. Finish saving the workbook
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name="Nexora-Advanced-Analytics-Report.xlsx",
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

    except Exception as e:

        print("EXCEL EXPORT ERROR:", str(e))

        return jsonify({
            "success": False,
            "error": "Excel export failed. Please check the server logs."
    }), 500

# =====================================
# ERROR HANDLERS
# =====================================
@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "File is too large. Maximum size is 10 MB."
    }), 413



# =====================================
# START SERVER
# =====================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )
