# 🏪 MSME Order + Inventory Agent — AI-Powered Kirana Store Automation

> **Submission for UiPath AgentHack 2026**  
> *Empowering small Indian retail businesses (Kirana stores) with Google Gemini AI and UiPath Automation Cloud orchestration.*

---

## 📖 Project Overview

Small retail businesses (Kirana stores) in India process dozens of customer orders daily via text messages, handwritten lists, and voice notes. They are written in a mix of English, Hindi, and Hinglish (e.g., *"Bhai 15 kg atta aur 10 litre tel bhej do"*). Manually reading these orders, checking stock, making shopping lists for shortages, and updating ledgers is time-consuming and error-prone.

The **MSME Order + Inventory Agent** automates this entire lifecycle:
1. **Receives order messages** in natural, multilingual text (English, Hindi, Hinglish, or mixed).
2. **Parses & extracts items/quantities** using Google Gemini AI, mapping informal names (like *atta*, *cheeni*, *tel*) to inventory items.
3. **Checks real-time inventory** using a local SQLite database.
4. **Detects shortages** and calculates estimated costs of replenishment.
5. **Generates structured Purchase Requests (PRs)** automatically. If a PR is high value (above ₹10,000), it routes for manual human approval.
6. **Deducts fulfilled stock** and saves the order record.
7. **Generates a professional business summary** via Google Gemini.
8. **Orchestrates decisions with UiPath Automation Cloud** for seamless automation.

---

## 🏗️ System Architecture

The following Mermaid diagram visualizes the flow of order messages through the AI agent pipeline and the UiPath Orchestration Layer:

```mermaid
graph TD
    A[📱 Multilingual Order Message] --> B[🚀 FastAPI Backend /api/process-order]
    B --> C[🤖 6-Step AI Agent Pipeline]
    
    subgraph "6-Step AI Agent Pipeline"
        C1[① Parse Order - Gemini AI] --> C2[② Check Inventory - SQLite]
        C2 --> C3[③ Detect Shortages - Logic Engine]
        C3 --> C4[④ Generate Purchase Request - DB]
        C4 --> C5[⑤ Update Inventory - Stock Deduction]
        C5 --> C6[⑥ Generate Summary - Gemini AI]
    end
    
    C6 --> D[📊 Web Dashboard Updates]
    
    B --> E[⚡ UiPath Orchestration /api/uipath/process-order]
    E --> F{⚙️ UiPath Maestro Decision}
    F -->|PR < 10k: Auto-Approved| G[📦 Process Invoice & Update Inventory]
    F -->|PR > 10k: Needs Review| H[👥 UiPath Action Center Task]
    H -->|Human Approves| G
    H -->|Human Rejects| I[❌ Cancel Order / Adjust PR]
```

---

## 🚀 Key Features

### 1. 🌐 Multilingual AI Parsing (English / हिन्दी / Hinglish)
Handles messy, real-world customer text messages. Using `gemini-2.0-flash`, it maps colloquial words like *chini* or *atta* to catalog items like *sugar* and *wheat flour*, handling units, quantities, and abbreviations accurately.

### 2. ⚡ Enterprise-Grade UiPath Integration
Exposes a dedicated automation endpoint (`/api/uipath/process-order`) that computes structured decision factors (e.g., `confidence_score`, `priority_score`, `reorder_recommendation`, `needs_human_review`). This allows UiPath Robots to orchestrate stock refills, email vendors, and trigger approvals without complex scripting.

### 3. 👥 Human-in-the-Loop Safeguards
Implements financial threshold rules. High-value shortage purchases (e.g., total restocking cost exceeding ₹10,000) are flagged for human approval. These can be integrated directly with **UiPath Action Center**.

### 4. 📈 Business Intelligence Dashboard
A premium glassmorphic user interface loaded with:
- **Real-Time KPIs**: Order success rate, inventory health score, total catalog valuation, and pending reorder funds.
- **Dynamic CSS Bar Charts**: Live visualization of top ordered items and inventory values by category.
- **Audit Logs**: Full history log of orders and their statuses.
- **Physical-Receipt Styled Invoices**: Instant PDF-style print and preview tool for store owners to generate receipts for customer collections.

---

## 🛠️ Technology Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **AI Models**: [Google Gemini 2.0 Flash](https://aistudio.google.com/) via the new `google-genai` SDK
- **Database**: SQLite (WAL mode enabled for concurrent reads/writes)
- **Frontend**: Vanilla HTML5, CSS3 Variables (Dark glassmorphism, animated gradients), Vanilla JavaScript
- **Orchestration**: UiPath Maestro BPMN Workflow & Action Center

---

## 🚀 Setup and Installation

### Prerequisites
- Python 3.9 or higher
- A Google Gemini API Key (Get a free key at [Google AI Studio](https://aistudio.google.com/))

### Step 1: Clone and Configure
1. Navigate to the project root directory.
2. Create a `.env` file from the example template:
   ```bash
   cp .env.example .env
   ```
3. Open the `.env` file and insert your Google Gemini API Key:
   ```env
   GEMINI_API_KEY=your_actual_gemini_api_key_here
   ```

### Step 2: Install Backend Dependencies
1. Navigate to the `backend` directory:
   ```bash
   cd backend
   ```
2. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

### Step 3: Seed Database
Populate your SQLite database with default inventory items (rice, oil, sugar, tea, flour, soap, etc.) by running:
```bash
python seed_data.py
```
This will initialize the SQLite database at `backend/data/msme_agent.db` and log the seeded categories.

### Step 4: Run the Backend Server
Start the FastAPI app using Uvicorn:
```bash
uvicorn main:app --reload
```
The server will start at `http://127.0.0.1:8000`. You can view the automated OpenAPI documentation at `http://127.0.0.1:8000/docs`.

### Step 5: Launch the Frontend Dashboard
Since the frontend is built using zero-dependency Vanilla JS/CSS, you can launch it instantly:
- Open `frontend/index.html` directly in your browser.
- Alternatively, open a **new terminal window/tab** (from the project root) and run a local Python HTTP server:
  ```bash
  cd frontend
  python -m http.server 5173
  ```
- Visit `http://localhost:5173` to see the dashboard.

---

## 🔌 UiPath Integration API Guide

UiPath Robots can use the specialized `/api/uipath/process-order` endpoint to process messages.

### Request Format
* **Endpoint**: `POST http://127.0.0.1:8000/api/uipath/process-order`
* **Content-Type**: `application/json`
* **Body**:
  ```json
  {
    "order_text": "Need 50 kg sugar, 10 litres oil and 5 kg rice urgently"
  }
  ```

### Response Format
```json
{
  "order_id": 14,
  "status": "completed_with_shortages",
  "items_parsed": 3,
  "items_in_stock": 2,
  "items_shortage": 1,
  "confidence_score": 100,
  "priority_score": 65,
  "reorder_recommendation": "URGENT",
  "decision": "NEEDS_HUMAN_REVIEW",
  "approval_required": true,
  "shortage_cost": 2000,
  "purchase_request_id": 5,
  "purchase_request_total": 2000.0,
  "summary": "Processed order #14. Sugar is short by 50 kg. Raising a Purchase Request for ₹2000.",
  "shortage_items": [
    {
      "item": "sugar",
      "shortage": 50,
      "unit": "kg"
    }
  ],
  "pipeline_duration_ms": 320
}
```

### Automation Decision Rules
1. **`decision` = `"APPROVE"`**: The order can be fulfilled immediately. The Robot should print the receipt, packaging label, and trigger customer notification.
2. **`decision` = `"NEEDS_HUMAN_REVIEW"`**: Trigger a UiPath Action Center task containing the order summary and PR details. The Robot waits for approval before releasing stock.

---

## 📄 License
This project is submitted for the **UiPath AgentHack 2026** and is open-source under the MIT License.
