# 🏪 MSME Order + Inventory Agent — AI-Powered Kirana Store Automation

> **Submission for UiPath AgentHack 2026**  
> *Empowering small Indian retail businesses (Kirana stores) with Google Gemini AI, robust local fallbacks, and UiPath Automation Cloud orchestration.*

---

## ⚡ 🏆 Judge Quick Start (Run in 30 Seconds!)

Judges can run this application locally to test all features instantly, even if they don't have a Google Gemini API key or a live UiPath Robot setup configured:

### Step 1: Set Up & Config
1. **Clone & Configure**: Copy the `.env.example` file to `.env`:
   ```bash
   cp .env.example .env
   ```
2. **API Key (Optional)**: Open `.env` and add your `GEMINI_API_KEY`. 
   *(Note: If you do not have a Gemini key, the application automatically runs a robust Local Regex Parser fallback to parse orders and use default summaries, making it fully testable immediately!)*

### Step 2: Install & Initialize
1. **Install Python Packages**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
2. **Seed the Inventory**: Initialize the SQLite database with default categories (oil, flour, rice, soap, dairy, etc.):
   ```bash
   python seed_data.py
   ```

### Step 3: Run the Servers
1. **Start the FastAPI Backend** (from the `backend` directory):
   ```bash
   uvicorn main:app --reload
   ```
2. **Start the Frontend Dashboard**: 
   Open `frontend/index.html` directly in any web browser! (Or serve it using python: `cd frontend && python -m http.server 5173`).

---

## 📖 Project Overview

Small retail businesses (Kirana stores) in India process dozens of customer orders daily via WhatsApp, text messages, and voice notes. They are written in informal, multilingual text (Hinglish/Hindi-English mixed, e.g., *"Bhai 15 kg atta aur 10 litre tel bhej do"*). Manually reading these orders, checking stock, making supplier lists for shortages, and updating ledgers is slow and error-prone.

The **MSME Order + Inventory Agent** automates this entire lifecycle:
1. **Receives order messages** in natural, multilingual text (English, Hindi, or Hinglish).
2. **Parses & extracts items/quantities** using Google Gemini AI, mapping informal names (like *atta*, *cheeni*, *tel*) to inventory items.
3. **Checks real-time inventory** using a local SQLite database.
4. **Detects shortages** and calculates estimated costs of replenishment.
5. **Generates structured Purchase Requests (PRs)** automatically. If a PR is high value (above ₹10,000), it routes for approval.
6. **Deducts fulfilled stock** and saves the order record.
7. **Generates a professional business summary** via Google Gemini.
8. **Orchestrates decisions with UiPath Automation Cloud** for seamless backend automation.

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
        C5 --> C6[⑥ Generate Summary - Gemini AI/Fallback]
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

### 1. 🎤 Multilingual Voice Order Simulation (Web Speech API)
Judges can click the **Speak Order 🎤** button on the dashboard to speak an order. Hooked into browser-native speech recognition (`hi-IN`), it transcribes spoken Hinglish, Hindi, and English (e.g., *"dus kilo chini aur pachas packet biscuit"* or *"need 5 kg rice"*), automatically populating the parser text area.

### 2. 🏪 Standing PR approvals & Stock Replenishment
The dashboard includes a dedicated **Reorders** tab that simulates UiPath Action Center's approval screen. When shortages trigger a pending Purchase Request, the store owner can click **Approve & Replenish** directly in the UI. This increments the inventory items in the database in real-time, completing the automation loop.

### 3. 🟢 WhatsApp Invoice/Receipt Sharing
Once an order is parsed and stock is allocated, the dashboard generates a professional, physical-receipt styled invoice. Click **Share on WhatsApp 🟢** to instantly generate a beautifully formatted receipt text message and open WhatsApp to send it directly to the customer.

### 4. 🧠 Hybrid LLM + Regex Parser Fallback
If the Gemini API key runs out of daily quota (429 Rate Limit) or is not provided, the application automatically switches to:
- A custom **Regex Fallback Parser** that extracts quantities and matches colloquial Hinglish terms to inventory items.
- A **Warning Status Badge ⚠️** for the summary step of the pipeline instead of crashing, ensuring the UI remains active and successful.

### 5. ⚡ Enterprise-Grade UiPath Integration
Exposes a dedicated automation endpoint (`/api/uipath/process-order`) that computes structured decision factors (e.g., `confidence_score`, `priority_score`, `reorder_recommendation`, `needs_human_review`). This allows UiPath Robots to orchestrate stock refills, email vendors, and trigger approvals without complex scripting.

---

## 🛠️ Technology Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **AI Models**: [Google Gemini 2.0 Flash](https://aistudio.google.com/) via the new `google-genai` SDK
- **Database**: SQLite (WAL mode enabled for concurrent reads/writes)
- **Frontend**: Vanilla HTML5, CSS3 Variables (Dark glassmorphism, animated gradients), Vanilla JavaScript (No-build system, zero-dependency)
- **Orchestration**: UiPath Maestro BPMN Workflow & Action Center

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
