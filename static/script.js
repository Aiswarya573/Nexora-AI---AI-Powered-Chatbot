
// ============================================
// NEXORA AI - MAIN JAVASCRIPT
// ============================================

let currentChatId = null;
let currentController = null;

let recognition = null;
let isListening = false;

let currentDataset = false;
let currentPDF = false;


// ============================================
// DOM ELEMENTS
// ============================================

const chatBox = document.getElementById("chat-box");
const messageInput = document.getElementById("message");

const sendBtn = document.getElementById("send-btn");
const stopBtn = document.getElementById("stop-btn");

const historyContainer = document.getElementById("chat-history");

const pdfInput = document.getElementById("pdf-input");
const pdfStatus = document.getElementById("document-status");

const datasetInput = document.getElementById("dataset-input");
const datasetStatus = document.getElementById("dataset-status");


// ============================================
// API HELPER
// ============================================

async function apiRequest(url, options = {}) {

    const response = await fetch(url, options);

    let result;

    try {
        result = await response.json();
    } catch {
        throw new Error("Invalid server response.");
    }

    if (!response.ok) {
        throw new Error(result.error || "Something went wrong.");
    }

    return result;
}


// ============================================
// MESSAGE DISPLAY
// ============================================

function removeWelcome() {

    const welcome = chatBox.querySelector(".welcome");

    if (welcome) welcome.remove();
}


function showWelcome() {

    chatBox.innerHTML = `
        <div class="welcome">
            <div class="welcome-icon">✦</div>
            <h1>Hello! Welcome to Nexora AI.</h1>
            <p>
                Upload a PDF or dataset, use your voice,
                or ask me anything.
            </p>
        </div>
    `;
}


function scrollToBottom() {
    chatBox.scrollTop = chatBox.scrollHeight;
}


function addMessage(role, content) {

    removeWelcome();

    const message = document.createElement("div");
    message.className = `message ${role}`;

    const text = document.createElement("div");
    text.className = "message-text";
    text.textContent = content;

    message.appendChild(text);

    if (role === "bot" && content.trim()) {

        const speakButton = document.createElement("button");

        speakButton.className = "message-speak-btn";
        speakButton.type = "button";
        speakButton.textContent = "🔊 Speak";

        speakButton.addEventListener("click", () => {
            speakText(content);
        });

        message.appendChild(speakButton);
    }

    chatBox.appendChild(message);
    scrollToBottom();

    return { message, text };
}


// ============================================
// CHAT HISTORY
// ============================================

async function loadChatHistory() {

    try {

        const result = await apiRequest("/chats");

        historyContainer.innerHTML = "";

        result.chats.forEach(chat => {

            const row = document.createElement("div");
            row.className = "history-row";

            const button = document.createElement("button");
            button.className = "history-item";

            if (Number(chat.id) === Number(currentChatId)) {
                button.classList.add("active");
            }

            button.textContent = chat.title || "New Chat";
            button.onclick = () => loadChat(chat.id);

            const menu = document.createElement("button");

            menu.className = "menu-btn";
            menu.textContent = "⋮";
            menu.title = "Conversation options";

            menu.onclick = () => {

                const action = prompt("Type rename or delete:");

                if (action === "rename") renameChat(chat.id);
                if (action === "delete") deleteChat(chat.id);
            };

            row.append(button, menu);
            historyContainer.appendChild(row);

        });

    } catch (error) {
        console.error("History error:", error);
    }
}


// ============================================
// NEW CHAT
// ============================================

async function newChat() {

    stopSpeaking();
    stopListening();

    if (currentController) {
        currentController.abort();
        currentController = null;
    }

    try {

        const result = await apiRequest("/new-chat", {
            method: "POST"
        });

        currentChatId = result.chat_id;

        currentDataset = false;
        currentPDF = false;

        showWelcome();
        resetFileStatuses();

        await loadChatHistory();

    } catch (error) {
        alert(error.message);
    }
}


// ============================================
// LOAD CHAT
// ============================================

async function loadChat(chatId) {

    stopSpeaking();
    stopListening();

    if (currentController) {
        currentController.abort();
        currentController = null;
    }

    try {

        const result = await apiRequest(`/load-chat/${chatId}`);

        currentChatId = result.chat_id;

        chatBox.innerHTML = "";

        if (!result.messages.length) {

            showWelcome();

        } else {

            result.messages.forEach(item => {

                addMessage(
                    item.role === "user" ? "user" : "bot",
                    item.content
                );

            });
        }

        // Restore PDF, dataset and chart recommendations.
        await refreshFileStatuses();

        await loadChatHistory();

        document.getElementById("sidebar").classList.remove(
            "sidebar-open"
        );

    } catch (error) {
        alert(error.message);
    }
}


// ============================================
// RENAME CHAT
// ============================================

async function renameChat(chatId) {

    const title = prompt("Enter new chat title:");

    if (!title || !title.trim()) return;

    try {

        await apiRequest(`/rename-chat/${chatId}`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                title: title.trim()
            })

        });

        await loadChatHistory();

    } catch (error) {
        alert(error.message);
    }
}


// ============================================
// DELETE CHAT
// ============================================

async function deleteChat(chatId) {

    if (!confirm("Delete this conversation?")) return;

    try {

        await apiRequest(`/delete-chat/${chatId}`, {
            method: "POST"
        });

        if (Number(currentChatId) === Number(chatId)) {

            currentChatId = null;

            currentDataset = false;
            currentPDF = false;

            showWelcome();
            resetFileStatuses();
        }

        await loadChatHistory();

    } catch (error) {
        alert(error.message);
    }
}


// ============================================
// SEND MESSAGE
// ============================================

async function sendMessage() {

    const message = messageInput.value.trim();

    if (!message || currentController) return;

    let botMessage;

    try {

        if (!currentChatId) {

            const chat = await apiRequest("/new-chat", {
                method: "POST"
            });

            currentChatId = chat.chat_id;
        }

        stopSpeaking();

        addMessage("user", message);

        messageInput.value = "";
        messageInput.style.height = "auto";

        sendBtn.disabled = true;
        stopBtn.style.display = "inline-block";

        botMessage = addMessage("bot", "");

        currentController = new AbortController();

        const response = await fetch("/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message,
                chat_id: currentChatId
            }),

            signal: currentController.signal
        });

        if (!response.ok) {

            let errorData = {};

            try {
                errorData = await response.json();
            } catch {}

            throw new Error(
                errorData.error || "Chat request failed."
            );
        }

        if (!response.body) {
            throw new Error("Streaming is not supported.");
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";
        let fullResponse = "";

        while (true) {

            const { value, done } = await reader.read();

            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split("\n");
            buffer = lines.pop();

            for (const line of lines) {

                if (!line.trim()) continue;

                const data = JSON.parse(line);

                if (data.error) {
                    throw new Error(data.error);
                }

                if (data.token) {

                    fullResponse += data.token;

                    botMessage.text.textContent = fullResponse;

                    scrollToBottom();
                }

                if (data.done && data.chat_id) {
                    currentChatId = data.chat_id;
                }
            }
        }

        if (buffer.trim()) {

            const data = JSON.parse(buffer);

            if (data.error) throw new Error(data.error);

            if (data.done && data.chat_id) {
                currentChatId = data.chat_id;
            }
        }

        if (!fullResponse) {
            botMessage.text.textContent =
                "No response received from Ollama.";
        }

        const speakButton = document.createElement("button");

        speakButton.className = "message-speak-btn";
        speakButton.type = "button";
        speakButton.textContent = "🔊 Speak";

        speakButton.onclick = () => {
            speakText(fullResponse);
        };

        botMessage.message.appendChild(speakButton);

        await loadChatHistory();

    } catch (error) {

        if (error.name !== "AbortError") {

            console.error(error);

            if (botMessage) {
                botMessage.text.textContent = "Error: " + error.message;
            }
        }

    } finally {

        currentController = null;

        sendBtn.disabled = false;
        stopBtn.style.display = "none";

        messageInput.focus();
    }
}


// ============================================
// STOP GENERATION
// ============================================

function stopGeneration() {

    if (currentController) {
        currentController.abort();
        currentController = null;
    }

    sendBtn.disabled = false;
    stopBtn.style.display = "none";
}


// ============================================
// PDF UPLOAD
// ============================================

function selectPdf() {

    if (!currentChatId) {
        alert("Create a chat before uploading a PDF.");
        return;
    }

    pdfInput.click();
}


pdfInput.addEventListener("change", async () => {

    const file = pdfInput.files[0];

    if (!file) return;

    const formData = new FormData();

    formData.append("file", file);
    formData.append("chat_id", currentChatId);

    pdfStatus.textContent = "Uploading PDF...";

    try {

        const result = await apiRequest("/upload-pdf", {
            method: "POST",
            body: formData
        });

        currentPDF = true;

        pdfStatus.textContent =
            `PDF: ${result.filename} (${result.pages} pages)`;

        document.getElementById("remove-document-btn").style.display =
            "inline-block";

    } catch (error) {

        pdfStatus.textContent = error.message;

    } finally {

        pdfInput.value = "";
    }
});


// ============================================
// REMOVE PDF
// ============================================

async function removeDocument() {

    if (!currentChatId) return;

    try {

        await apiRequest("/remove-pdf", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                chat_id: currentChatId
            })
        });

        currentPDF = false;

        pdfStatus.textContent = "No document uploaded";

        document.getElementById("remove-document-btn").style.display =
            "none";

    } catch (error) {
        alert(error.message);
    }
}


// ============================================
// DATASET UPLOAD
// ============================================

function selectDataset() {

    if (!currentChatId) {
        alert("Create a chat before uploading a dataset.");
        return;
    }

    datasetInput.click();
}


datasetInput.addEventListener("change", async () => {

    const file = datasetInput.files[0];

    if (!file) return;

    const formData = new FormData();

    formData.append("file", file);
    formData.append("chat_id", currentChatId);

    datasetStatus.textContent = "Analyzing dataset...";

    try {

        const result = await apiRequest("/upload-dataset", {

            method: "POST",
            body: formData

        });

        currentDataset = true;

        datasetStatus.textContent = `Dataset: ${result.filename}`;

        document.getElementById("remove-dataset-btn").style.display =
            "inline-block";

        displayDatasetAnalysis(result.analysis);

        if (result.insights) {
            displayAIInsights(result.insights);
        }

        // Create dataset chart controls.
        if (
            result.analysis &&
            Array.isArray(result.analysis.column_names)
        ) {

            createChartPanel(result.analysis.column_names);

            // Automatically load chart recommendations.
            await loadChartRecommendations();
        }

    } catch (error) {

        console.error("Dataset upload error:", error);

        datasetStatus.textContent = error.message;

    } finally {

        datasetInput.value = "";
    }
});


// ============================================
// DISPLAY DATASET ANALYSIS
// ============================================

function displayDatasetAnalysis(analysis) {

    const details = [
        "DATASET ANALYSIS",
        "-----------------------",
        `Total Rows: ${analysis.total_rows}`,
        `Total Columns: ${analysis.total_columns}`,
        "",
        "Column Names:",
        (analysis.column_names || []).join(", "),
        "",
        "Data Types:",
        JSON.stringify(analysis.data_types, null, 2),
        "",
        "Missing Values:",
        JSON.stringify(analysis.missing_values, null, 2),
        "",
        "Numerical Summary:",
        analysis.numerical_summary
    ].join("\n");

    addMessage("bot", details);
}


// ============================================
// DAY 19 - AI DATASET INSIGHTS
// ============================================

function displayAIInsights(insights) {

    const result = addMessage(
        "bot",
        "AI-GENERATED DATASET INSIGHTS\n\n" + insights
    );

    result.message.classList.add("ai-insights");
}


async function generateDatasetInsights() {

    if (!currentChatId || !currentDataset) {
        alert("Upload a dataset first.");
        return;
    }

    datasetStatus.textContent = "Generating AI insights...";

    try {

        const result = await apiRequest("/dataset-insights", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                chat_id: currentChatId
            })
        });

        displayAIInsights(result.insights);

        datasetStatus.textContent = "AI insights generated.";

    } catch (error) {

        datasetStatus.textContent = error.message;
    }
}


// ============================================
// DAY 21 - DATA VISUALIZATION
// ============================================

function createChartPanel(columns) {

    const oldPanel = document.getElementById("chart-panel");

    if (oldPanel) oldPanel.remove();

    const panel = document.createElement("div");

    panel.id = "chart-panel";
    panel.className = "chart-panel";

    panel.innerHTML = `
        <h3>DATA VISUALIZATION</h3>

        <p>Select your chart type and columns.</p>

        <label for="chart-type">Chart Type</label>

        <select id="chart-type">
            <option value="bar">Bar Chart</option>
            <option value="line">Line Chart</option>
            <option value="scatter">Scatter Chart</option>
            <option value="pie">Pie Chart</option>
            <option value="histogram">Histogram</option>
        </select>

        <label for="chart-x">X Axis / Category</label>
        <select id="chart-x"></select>

        <label for="chart-y">Y Axis / Value</label>

        <select id="chart-y">
            <option value="">Count (automatic)</option>
        </select>

        <button id="generate-chart-btn" type="button">
            Generate Chart
        </button>

        <p id="dataset-chart-status"></p>

        <div id="dataset-chart-output"></div>

        <button id="generate-report-btn" type="button">

        Generate Analytics Report

        </button>
        <p id="report-status"></p>
        <div id="analytics-report"></div>

        <button id="download-report-btn" type="button">
         Download PDF Report
         </button>

         <button id="download-excel-btn" type="button">
         Download Excel Report
         </button>
    `;
    chatBox.appendChild(panel);

    const xSelect = document.getElementById("chart-x");
    const ySelect = document.getElementById("chart-y");

    columns.forEach(column => {

        const xOption = document.createElement("option");

        xOption.value = column;
        xOption.textContent = column;

        xSelect.appendChild(xOption);

        const yOption = document.createElement("option");

        yOption.value = column;
        yOption.textContent = column;

        ySelect.appendChild(yOption);
    });

    document.getElementById("generate-chart-btn")
        .addEventListener("click", generateDatasetChart);
    document.getElementById("generate-report-btn")
        .addEventListener("click", generateAnalyticsReport);
    document.getElementById("download-report-btn")
    .addEventListener("click", downloadAnalyticsReport);
    document.getElementById("download-excel-btn")
    .addEventListener("click", downloadAnalyticsExcel);
    scrollToBottom();
}



async function loadChartRecommendations() {

    const container = document.getElementById("chart-recommendations");
    const aiStatus = document.getElementById("ai-chart-status");

    if (!container) return;

    if (!currentChatId || !currentDataset) {
        container.innerHTML =
            "<p>Upload a dataset to get chart recommendations.</p>";
        return;
    }

    container.innerHTML = "<p>Finding suitable charts...</p>";

    if (aiStatus) {
        aiStatus.textContent = "";
    }

    try {

        const chatId = currentChatId;

        const result = await apiRequest(
            `/recommend-charts?chat_id=${encodeURIComponent(chatId)}`
        );

        if (result.success === false) {
            throw new Error(
                result.error || "Could not get recommendations."
            );
        }

        if (chatId !== currentChatId) return;

        const recommendations = result.recommendations || [];

        await renderChartRecommendations(recommendations, chatId);

        if (aiStatus) {
            aiStatus.textContent =
                result.message || "Chart recommendations are ready.";
        }

        return recommendations;

    } catch (error) {

        console.error("Recommendation error:", error);

        container.innerHTML = "";

        const errorText = document.createElement("p");
        errorText.textContent =
            "Unable to load recommendations: " + error.message;

        container.appendChild(errorText);

        return null;
    }
}

// ============================================
// DAY 26 - GENERATE CHART PREVIEW
// ============================================

async function generateRecommendationPreview(
    item,
    previewContainer,
    chatId
) {

    previewContainer.innerHTML =
        "<p>Generating chart preview...</p>";

    try {

        const chartType = (
            item.chart_type ||
            item.type ||
            ""
        ).toLowerCase();

        const xColumn =
            item.x_column ||
            item.x_axis ||
            item.x ||
            item.category ||
            item.column ||
            "";

        const yColumn =
            item.y_column ||
            item.y_axis ||
            item.y ||
            item.value ||
            "";

        if (!chartType || !xColumn) {
            throw new Error("Chart details are incomplete.");
        }

        const result = await apiRequest("/generate-chart", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                chat_id: chatId,

                chart_type: chartType,

                x_column: xColumn,

                y_column: chartType === "pie"
                    ? null
                    : (yColumn || null)
            })
        });

        if (chatId !== currentChatId) return;

        if (typeof Plotly === "undefined") {
            throw new Error("Plotly library did not load.");
        }

        const figure = JSON.parse(result.chart);

        previewContainer.innerHTML = "";

        const chartDiv = document.createElement("div");

        chartDiv.className = "recommendation-chart-preview";

        chartDiv.style.width = "100%";
        chartDiv.style.height = "260px";

        previewContainer.appendChild(chartDiv);

        const layout = {
            ...figure.layout,
            autosize: true,
            height: 260,
            margin: {
                l: 35,
                r: 20,
                t: 35,
                b: 45
            },
            font: {
                size: 10
            }
        };

        await Plotly.newPlot(
            chartDiv,
            figure.data,
            layout,
            {
                responsive: true,
                displayModeBar: false,
                displaylogo: false
            }
        );

    } catch (error) {

        console.error("Preview error:", error);

        previewContainer.innerHTML = "";

        const errorMessage = document.createElement("p");

        errorMessage.textContent =
            "Preview unavailable: " + error.message;

        previewContainer.appendChild(errorMessage);
    }
}


// ============================================
// DAY 26 - DISPLAY CHART RECOMMENDATIONS
// WITH ACTUAL CHART PREVIEWS
// ============================================

async function renderChartRecommendations(
    recommendations,
    chatId = currentChatId
) {

    const container =
        document.getElementById("chart-recommendations");

    if (!container) return;

    container.innerHTML = "";

    if (!recommendations || recommendations.length === 0) {

        container.textContent =
            "No chart recommendations available.";

        return;
    }

    const items = Array.isArray(recommendations)
        ? recommendations
        : [recommendations];

    for (let index = 0; index < items.length; index++) {

        if (chatId !== currentChatId) return;

        const item = items[index];

        const card = document.createElement("div");

        card.className = "recommendation-card";

        // Chart title
        const title = document.createElement("h4");

        const chartType =
            item.chart_type ||
            item.type ||
            item.chart ||
            "Suggested Chart";

        title.textContent =
            `${index + 1}. ${chartType}`;

        card.appendChild(title);

        // Recommendation reason
        const description = document.createElement("p");

        description.textContent =
            item.reason ||
            item.description ||
            "Recommended visualization for your dataset.";

        card.appendChild(description);

        // Column names
        const xColumn =
            item.x_column ||
            item.x_axis ||
            item.x ||
            item.category ||
            item.column ||
            "";

        const yColumn =
            item.y_column ||
            item.y_axis ||
            item.y ||
            item.value ||
            "";

        const details = document.createElement("p");

        details.textContent =
            `X Axis: ${xColumn || "Not specified"} | Y Axis: ${yColumn || "Automatic"}`;

        card.appendChild(details);

        // Chart preview container
        const previewContainer = document.createElement("div");

        previewContainer.className =
            "recommendation-preview-container";

        previewContainer.innerHTML =
            "<p>Preparing preview...</p>";

        card.appendChild(previewContainer);

        // Use chart button
        const useButton = document.createElement("button");

        useButton.type = "button";
        useButton.textContent = "Use This Chart";

        useButton.addEventListener("click", () => {

            applyChartRecommendation(item);

        });

        card.appendChild(useButton);

        container.appendChild(card);

        // Generate actual Plotly preview
        await generateRecommendationPreview(
            item,
            previewContainer,
            chatId
        );
    }
}


// ============================================
// DAY 28 - APPLY CHART RECOMMENDATION
// ============================================

function applyChartRecommendation(item) {

    const chartType = (
        item.chart_type ||
        item.type ||
        ""
    ).toLowerCase();

    const xColumn =
        item.x_column ||
        item.x_axis ||
        item.x ||
        item.category ||
        item.column ||
        "";

    const yColumn =
        item.y_column ||
        item.y_axis ||
        item.y ||
        item.value ||
        "";

    const chartTypeSelect =
        document.getElementById("chart-type");

    const xSelect =
        document.getElementById("chart-x");

    const ySelect =
        document.getElementById("chart-y");

    if (!chartTypeSelect || !xSelect || !ySelect) {
        alert("Chart panel is not available.");
        return;
    }

    chartTypeSelect.value = chartType;
    xSelect.value = xColumn;
    ySelect.value = yColumn;

    // Automatically generate selected chart.
    generateDatasetChart();

    // Scroll to chart panel.
    document.getElementById("chart-panel").scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}

// ============================================
// DAY 31 - ANALYTICS REPORT GENERATOR
// ============================================

async function generateAnalyticsReport() {

    if (!currentChatId || !currentDataset) {
        alert("Please upload a dataset first.");
        return;
    }

    const status = document.getElementById("report-status");
    const report = document.getElementById("analytics-report");

    status.textContent = "Generating analytics report...";
    report.innerHTML = "";

    try {

        const analysis = await apiRequest(
            `/analyze-dataset?chat_id=${encodeURIComponent(currentChatId)}`
        );

        if (!analysis.success || !analysis.analysis) {
            throw new Error("Dataset analysis unavailable.");
        }

        const data = analysis.analysis;

        const heading = document.createElement("h2");
        heading.textContent = "NEXORA AI - ANALYTICS REPORT";

        const summary = document.createElement("div");

        summary.innerHTML = `
            <h3>Dataset Summary</h3>
            <p>Total Rows: ${Number(data.total_rows) || 0}</p>
            <p>Total Columns: ${Number(data.total_columns) || 0}</p>
            <h3>Column Names</h3>
            <p></p>
        `;

        summary.querySelector("p:last-child").textContent =
            (data.column_names || []).join(", ");

        report.append(heading, summary);

        const insights = document.createElement("pre");

        insights.textContent =
            "Missing Values:\n" +
            JSON.stringify(data.missing_values, null, 2) +
            "\n\nData Types:\n" +
            JSON.stringify(data.data_types, null, 2);

        report.appendChild(insights);

        status.textContent = "Analytics report generated successfully.";

    } catch (error) {

        console.error("Report error:", error);

        status.textContent = "Error: " + error.message;
    }
}
// ============================================
// DAY 33 - PDF REPORT WITH CHARTS
// ============================================

async function downloadAnalyticsReport() {

    const report = document.getElementById("analytics-report");

    const status = document.getElementById("report-status");

    if (!report || !report.innerText.trim()) {
        alert("Please generate the analytics report first.");
        return;
    }

    if (!window.jspdf) {
        alert("PDF library did not load.");
        return;
    }

    const chartElements = [
        ...document.querySelectorAll(
            "#dataset-chart-output .js-plotly-plot, " +
            "#ai-chart-container .js-plotly-plot, " +
            "#chart-recommendations .js-plotly-plot"
        )
    ];

    try {

        status.textContent = "Creating PDF with charts...";

        const { jsPDF } = window.jspdf;

        const pdf = new jsPDF("p", "mm", "a4");

        const margin = 15;

        const pageWidth = pdf.internal.pageSize.getWidth();
        const pageHeight = pdf.internal.pageSize.getHeight();

        let y = 20;

        // Report heading
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(18);

        pdf.text("NEXORA AI", margin, y);

        y += 10;

        pdf.setFontSize(14);

        pdf.text("Analytics Report", margin, y);

        y += 12;

        // Report text
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(10);

        const lines = pdf.splitTextToSize(
            report.innerText,
            pageWidth - margin * 2
        );

        for (const line of lines) {

            if (y > pageHeight - 20) {
                pdf.addPage();
                y = 20;
            }

            pdf.text(line, margin, y);

            y += 6;
        }

        // Add charts
        for (let i = 0; i < chartElements.length; i++) {

            const chart = chartElements[i];

            if (y > pageHeight - 100) {
                pdf.addPage();
                y = 20;
            }

            const image = await Plotly.toImage(chart, {
                format: "png",
                width: 1200,
                height: 700
            });

            pdf.setFont("helvetica", "bold");
            pdf.setFontSize(12);

            pdf.text(
                `Chart ${i + 1}`,
                margin,
                y
            );

            y += 8;

            pdf.addImage(
                image,
                "PNG",
                margin,
                y,
                pageWidth - margin * 2,
                85
            );

            y += 95;
        }

        pdf.save("Nexora-Complete-Analytics-Report.pdf");

        status.textContent =
            "Complete PDF report downloaded successfully.";

    } catch (error) {

        console.error("PDF report error:", error);

        status.textContent = "PDF export failed: " + error.message;
    }
}


// ============================================
// DAY 34 - DOWNLOAD EXCEL REPORT
// ============================================

async function downloadAnalyticsExcel() {

    if (!currentChatId || !currentDataset) {
        alert("Please upload a dataset first.");
        return;
    }

    const button = document.getElementById(
        "download-excel-btn"
    );

    const status = document.getElementById("report-status");

    try {

        button.disabled = true;

        status.textContent = "Creating Excel report...";

        const response = await fetch(
            `/export-analytics-excel?chat_id=${encodeURIComponent(currentChatId)}`
        );

        if (!response.ok) {

            const errorData = await response.json();

            throw new Error(
                errorData.error || "Excel download failed."
            );
        }

        const blob = await response.blob();

        const url = window.URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download = "Nexora-Analytics-Report.xlsx";

        document.body.appendChild(link);

        link.click();

        document.body.removeChild(link);

        window.URL.revokeObjectURL(url);

        status.textContent =
            "Excel report downloaded successfully!";

    } catch (error) {

        console.error("Excel Export Error:", error);

        status.textContent =
            "Excel export failed: " + error.message;

        alert(error.message);

    } finally {

        button.disabled = false;
    }
}

// ============================================
// GENERATE DATASET CHART
// ============================================

async function generateDatasetChart() {

    if (!currentChatId || !currentDataset) {
        alert("Upload a dataset first.");
        return;
    }

    const chartType = document.getElementById("chart-type").value;

    const xColumn = document.getElementById("chart-x").value;

    const yColumn = document.getElementById("chart-y").value;

    const status = document.getElementById("dataset-chart-status");

    const output = document.getElementById("dataset-chart-output");

    const button = document.getElementById("generate-chart-btn");

    if (!xColumn) {
        status.textContent = "Please select an X column.";
        return;
    }

    status.textContent = "Generating chart...";
    output.innerHTML = "";

    button.disabled = true;

    try {

        const result = await apiRequest("/generate-chart", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                chat_id: currentChatId,

                chart_type: chartType,

                x_column: xColumn,

                y_column: chartType === "pie"
                    ? null
                    : (yColumn || null)

            })
        });

        if (typeof Plotly === "undefined") {
            throw new Error("Plotly library did not load.");
        }

        const figure = JSON.parse(result.chart);

        const chartDiv = document.createElement("div");

        chartDiv.style.width = "100%";
        chartDiv.style.minHeight = "400px";

        output.appendChild(chartDiv);

        await Plotly.newPlot(
            chartDiv,
            figure.data,
            figure.layout,
            {
                responsive: true,
                displaylogo: false
            }
        );
        // Download Chart as PNG
const downloadButton = document.createElement("button");

downloadButton.textContent = "Download PNG";
downloadButton.type = "button";

downloadButton.addEventListener("click", async () => {

    try {

        await Plotly.downloadImage(chartDiv, {
            format: "png",
            filename: "nexora-chart",
            width: 1200,
            height: 800,
            scale: 2
        });

    } catch (error) {

        console.error("Download error:", error);

        alert("Unable to download chart.");

    }

});

output.appendChild(downloadButton);
// Download Chart as PDF
const pdfButton = document.createElement("button");

pdfButton.textContent = "Download PDF";
pdfButton.type = "button";

pdfButton.addEventListener("click", async () => {

    try {

        const image = await Plotly.toImage(chartDiv, {
            format: "png",
            width: 1200,
            height: 800
        });

        const { jsPDF } = window.jspdf;

        const pdf = new jsPDF("landscape", "mm", "a4");

        pdf.text("Nexora AI - Chart Report", 15, 15);

        pdf.addImage(image, "PNG", 15, 25, 267, 170);

        pdf.save("nexora-chart-report.pdf");

    } catch (error) {

        console.error("PDF export error:", error);

        alert("Unable to download PDF.");

    }

});

output.appendChild(pdfButton);
        status.textContent = "Chart generated successfully.";

        scrollToBottom();


    } catch (error) {

        console.error("Chart error:", error);

        status.textContent = "Error: " + error.message;

    } finally {

        button.disabled = false;
    }
}
// ============================================
// REMOVE DATASET
// ============================================

async function removeDataset() {

    if (!currentChatId) return;

    try {

        await apiRequest("/remove-dataset", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                chat_id: currentChatId
            })
        });

        currentDataset = false;

        datasetStatus.textContent = "No dataset uploaded";

        document.getElementById("remove-dataset-btn").style.display =
            "none";

        const oldPanel = document.getElementById("chart-panel");

        if (oldPanel) oldPanel.remove();

        const recommendations =
            document.getElementById("chart-recommendations");

        recommendations.innerHTML =
            "<p>Upload a dataset to get chart recommendations.</p>";

        document.getElementById("ai-chart-container").innerHTML = "";

        document.getElementById("ai-chart-status").textContent = "";

    } catch (error) {

        alert(error.message);
    }
}


// ============================================
// REFRESH FILE STATUSES
// ============================================

async function refreshFileStatuses() {

    if (!currentChatId) {

        resetFileStatuses();
        return;
    }

    try {

        const [pdfResult, datasetResult] = await Promise.all([

            apiRequest(`/pdf-status/${currentChatId}`),

            apiRequest(
                `/analyze-dataset?chat_id=${encodeURIComponent(currentChatId)}`
            ).catch(() => ({
                success: false
            }))

        ]);

        // Restore PDF status.
        currentPDF = pdfResult.uploaded;

        pdfStatus.textContent = currentPDF
            ? `PDF: ${pdfResult.filename}`
            : "No document uploaded";

        document.getElementById("remove-document-btn").style.display =
            currentPDF ? "inline-block" : "none";


        // Restore dataset status.
        currentDataset = datasetResult.success;

        document.getElementById("remove-dataset-btn").style.display =
            currentDataset ? "inline-block" : "none";

        datasetStatus.textContent = currentDataset
            ? "Dataset uploaded and ready"
            : "No dataset uploaded";


        // Restore chart controls and recommendations.
        if (
            datasetResult.success &&
            datasetResult.analysis &&
            Array.isArray(datasetResult.analysis.column_names)
        ) {

            createChartPanel(datasetResult.analysis.column_names);

            // Load recommendations for the selected chat.
            await loadChartRecommendations();

        } else {

            const oldPanel = document.getElementById("chart-panel");

            if (oldPanel) oldPanel.remove();

            const recommendations =
                document.getElementById("chart-recommendations");

            recommendations.innerHTML =
                "<p>Upload a dataset to get chart recommendations.</p>";
        }

    } catch (error) {

        console.error("File status error:", error);
    }
}


// ============================================
// RESET FILE STATUSES
// ============================================

function resetFileStatuses() {

    currentPDF = false;
    currentDataset = false;

    const chartPanel = document.getElementById("chart-panel");

    if (chartPanel) chartPanel.remove();

    pdfStatus.textContent = "No document uploaded";

    datasetStatus.textContent = "No dataset uploaded";

    document.getElementById("remove-document-btn").style.display =
        "none";

    document.getElementById("remove-dataset-btn").style.display =
        "none";

    document.getElementById("chart-recommendations").innerHTML =
        "<p>Upload a dataset to get chart recommendations.</p>";

    document.getElementById("ai-chart-container").innerHTML = "";

    document.getElementById("ai-chart-status").textContent = "";
}


// ============================================
// DAY 15 - SPEECH RECOGNITION
// ============================================

function initializeSpeechRecognition() {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    const micButton = document.getElementById("mic-btn");

    if (!SpeechRecognition) {

        micButton.disabled = true;

        micButton.title =
            "Speech recognition is not supported by this browser.";

        return;
    }

    recognition = new SpeechRecognition();

    recognition.lang = "en-IN";

    recognition.continuous = false;

    recognition.interimResults = true;

    recognition.onstart = () => {

        isListening = true;

        micButton.textContent = "🎧 Listening";

        micButton.classList.add("listening");
    };

    recognition.onresult = (event) => {

        let transcript = "";

        for (let i = 0; i < event.results.length; i++) {

            transcript += event.results[i][0].transcript;
        }

        messageInput.value = transcript;

        messageInput.style.height = "auto";

        messageInput.style.height =
            messageInput.scrollHeight + "px";
    };

    recognition.onerror = (event) => {

        console.error("Speech recognition error:", event.error);

        if (event.error === "not-allowed") {
            alert("Please allow microphone access.");
        }

        if (event.error === "no-speech") {
            console.log("No speech detected.");
        }
    };

    recognition.onend = () => {

        isListening = false;

        micButton.textContent = "🎙️";

        micButton.classList.remove("listening");
    };
}


function startListening() {

    if (!recognition) {

        alert("Speech recognition is not supported.");
        return;
    }

    if (isListening) {

        stopListening();
        return;
    }

    try {

        recognition.start();

    } catch (error) {

        console.error(error);
    }
}


function stopListening() {

    if (recognition && isListening) {
        recognition.stop();
    }
}


// ============================================
// DAY 16 - SPEECH SYNTHESIS
// ============================================

function speakText(text) {

    if (!("speechSynthesis" in window)) {

        alert("Speech synthesis is not supported.");
        return;
    }

    if (!text || !text.trim()) return;

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);

    utterance.lang = "en-IN";

    utterance.rate = 1;
    utterance.pitch = 1;
    utterance.volume = 1;

    window.speechSynthesis.speak(utterance);
}


function stopSpeaking() {

    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }
}


// ============================================
// THEME TOGGLE
// ============================================

function toggleTheme() {

    const currentTheme =
        document.documentElement.getAttribute("data-theme");

    const newTheme =
        currentTheme === "light" ? "dark" : "light";

    document.documentElement.setAttribute(
        "data-theme",
        newTheme
    );

    const button = document.getElementById("theme-toggle");

    button.textContent =
        newTheme === "light"
            ? "🌙 Dark Mode"
            : "☀️ Light Mode";

    localStorage.setItem("nexora-theme", newTheme);
}


// ============================================
// SIDEBAR
// ============================================

function toggleSidebar() {

    document.getElementById("sidebar").classList.toggle(
        "sidebar-open"
    );
}


// ============================================
// TEXTAREA AUTO RESIZE
// ============================================

messageInput.addEventListener("input", () => {

    messageInput.style.height = "auto";

    messageInput.style.height =
        Math.min(messageInput.scrollHeight, 150) + "px";
});


// ============================================
// ENTER TO SEND
// ============================================

messageInput.addEventListener("keydown", (event) => {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        sendMessage();
    }
});


// ============================================
// DAY 22 - AI CHART GENERATION
// ============================================

async function generateChartFromQuestion() {

    const questionInput =
        document.getElementById("chart-question");

    const status =
        document.getElementById("ai-chart-status");

    const chartContainer =
        document.getElementById("ai-chart-container");

    const button =
        document.getElementById("ai-chart-btn");

    const question = questionInput.value.trim();

    if (!question) {

        status.textContent = "Please enter a chart question.";
        return;
    }

    if (!currentChatId || !currentDataset) {

        status.textContent = "Please upload a dataset first.";
        return;
    }

    if (typeof Plotly === "undefined") {

        status.textContent = "Plotly library did not load.";
        return;
    }

    button.disabled = true;

    status.textContent = "Generating chart...";

    chartContainer.innerHTML = "";

    try {

        const result = await apiRequest(
            "/generate-chart-from-question",
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    chat_id: currentChatId,
                    question: question
                })
            }
        );

        if (result.success === false) {
            throw new Error(result.error || "Chart generation failed.");
        }

        const figure = JSON.parse(result.chart);

        const chartDiv = document.createElement("div");

        chartDiv.style.width = "100%";
        chartDiv.style.minHeight = "400px";

        chartContainer.appendChild(chartDiv);

        await Plotly.newPlot(
            chartDiv,
            figure.data,
            figure.layout,
            {
                responsive: true,
                displaylogo: false
            }
        );

        status.textContent =
            result.message || "Chart generated successfully!";

    } catch (error) {

        console.error("AI Chart Error:", error);

        status.textContent = error.message;

    } finally {

        button.disabled = false;
    }
}


// ============================================
// INITIALIZATION
// ============================================

async function initializeNexora() {

    // Restore theme.
    const savedTheme = localStorage.getItem("nexora-theme");

    if (savedTheme) {

        document.documentElement.setAttribute(
            "data-theme",
            savedTheme
        );

        document.getElementById("theme-toggle").textContent =
            savedTheme === "light"
                ? "🌙 Dark Mode"
                : "☀️ Light Mode";
    }

    initializeSpeechRecognition();

    await loadChatHistory();

    const chats = await apiRequest("/chats");

    if (chats.chats.length > 0) {

        await loadChat(chats.chats[0].id);

    } else {

        await newChat();
    }
}


// ============================================
// GLOBAL FUNCTIONS FOR HTML
// ============================================

window.speakText = speakText;
window.stopSpeaking = stopSpeaking;

window.newChat = newChat;
window.sendMessage = sendMessage;
window.stopGeneration = stopGeneration;

window.selectPdf = selectPdf;
window.removeDocument = removeDocument;

window.selectDataset = selectDataset;
window.removeDataset = removeDataset;

window.generateDatasetInsights = generateDatasetInsights;

window.startListening = startListening;
window.stopListening = stopListening;

window.toggleTheme = toggleTheme;
window.toggleSidebar = toggleSidebar;

window.generateChartFromQuestion = generateChartFromQuestion;


// ============================================
// START APPLICATION
// ============================================

document.addEventListener(
    "DOMContentLoaded",
    initializeNexora
);
