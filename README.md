# 🍽️ Twiggy Genie – AI Food Ordering Agent Using MCP

An AI-powered food ordering agent that understands natural language requests, recommends restaurants and dishes, manages shopping carts, and handles order placement through the Model Context Protocol (MCP).

## 🚀 Project Overview

Twiggy Genie is an intelligent food ordering application designed to simplify the food ordering experience.

Users can describe what they want in natural language, including food preferences, dietary restrictions, allergens, budget, and delivery time.

The agent interacts with a commerce backend through MCP tools to discover restaurants, retrieve menus, manage carts, preview orders, and track order status.

## ✨ Key Features

- **Natural Language Ordering:** Understands conversational food requests.
- **Restaurant Discovery:** Finds open restaurants based on city and food preferences.
- **Dietary Filtering:** Supports vegetarian, Jain, eggetarian, and non-vegetarian profiles.
- **Allergen Protection:** Filters dishes based on declared allergens.
- **Menu Exploration:** Retrieves suitable dishes and their prices.
- **Cart Management:** Adds, updates, and removes dishes.
- **Order Preview:** Displays the total amount and estimated delivery time before confirmation.
- **Order Confirmation:** Requires explicit confirmation before placing orders.
- **Order Tracking:** Provides order status and history.
- **High-Value Protection:** Requires additional confirmation for orders exceeding the applicable budget threshold.

## 🏗️ Architecture

The application consists of three major components:

1. **Twiggy Commerce API:** Handles restaurants, menus, user profiles, carts, pricing, and order lifecycle.
2. **MCP Server:** Exposes commerce operations through Streamable HTTP and authenticated MCP tools.
3. **Genie Web Application:** Provides a conversational interface using Streamlit and an AI-powered or rule-based agent.

### Architecture Flow

`User → Streamlit Genie → AI Agent → MCP Server → Commerce API → SQLite Database`

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Programming Language | Python |
| Backend | FastAPI |
| AI Agent | Rule-based planner, Google Gemini integration |
| Agent Protocol | Model Context Protocol (MCP) |
| Frontend | Streamlit |
| Database | SQLite |
| Data Format | JSON |
| Testing | Pytest |
| Deployment Configuration | Docker, Render |

## 🔧 MCP Tools

The MCP server exposes exactly eight commerce tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Finds suitable open restaurants |
| `get_menu` | Retrieves restaurant menus |
| `add_to_cart` | Adds, updates, or removes dishes |
| `view_cart` | Displays cart items and totals |
| `preview_order` | Generates an order preview |
| `place_order` | Places an order after confirmation |
| `track_order` | Retrieves order status and history |
| `cancel_order` | Cancels eligible orders |

## 📊 Dataset

The project dataset contains:

- 120 restaurants
- 3,000 dishes
- Restaurant and dish information in JSON format
- Sample user intents for evaluation

## ⚙️ Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/chandrikachintapalli/-twiggy-genie.git
cd -twiggy-genie
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Seed the dataset

```bash
python app.py data
```

Expected output:

```text
restaurants 120
dishes 3000
```

### 5. Start the backend

```bash
uvicorn server:app --host 127.0.0.1 --port 8000
```

### 6. Start the frontend

Open another terminal:

```bash
streamlit run genie.py
```

### 7. Run tests

```bash
pytest
```

## 🔍 MCP Inspector

The MCP server supports Streamable HTTP.

Start MCP Inspector:

```bash
npx @modelcontextprotocol/inspector
```

Connect using:

- Transport: Streamable HTTP
- URL: `http://localhost:8000/mcp`
- Authorization: `Bearer <token>`

Generate an evaluation token using the `/api/eval/token` endpoint.

## 🧪 Evaluation

Run the evaluation script:

```bash
python evaluations/run_evals.py
```

Results are saved in:

```text
evaluations/results.json
```

**Current verification status:**

- Pytest: Passed (10 tests).
- Rule-based agent evaluation: 34/40.
- Gemini: Tested against mocked responses.
- Docker and Render deployment: Not yet verified.

## 🔐 Configuration

For Gemini integration, configure your `GEMINI_API_KEY` environment variable before starting Streamlit.

Without the API key, the application uses the rule-based agent.

Never commit API keys, passwords, or `.env` files to GitHub.

## 🚧 Future Improvements

- Improve natural-language intent recognition.
- Expand automated evaluation coverage.
- Improve
