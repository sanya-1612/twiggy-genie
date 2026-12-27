# 🍃 Twiggy Genie

### Your Smart Food Ordering Assistant

<p align="center">
  <strong>Discover Restaurants • Explore Menus • Order Food • Track Deliveries</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Frontend-React-61DAFB?style=for-the-badge&logo=react&logoColor=black" />
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/MCP-Enabled-7B61FF?style=for-the-badge" />
</p>

---

## 🌟 About The Project

**Twiggy Genie** is a food ordering web application designed to make food discovery and ordering easier.

Users can explore restaurants, browse menus, manage their shopping cart, preview orders, and track order status through a simple web interface.

The project combines a React frontend, FastAPI backend, SQLite database, and a Streamable HTTP MCP server.

## ✨ Key Features

| Feature | Description |
|---|---|
| 🔐 Authentication | User registration and login |
| 👤 User Profile | Manage user details and preferences |
| 🍽️ Restaurant Discovery | Search and filter restaurants |
| 📋 Digital Menu | Browse available food items |
| 🥗 Food Preferences | Vegetarian and dietary preference checks |
| ⚠️ Allergen Safety | Validate allergen restrictions |
| 🛒 Smart Cart | Add, view, and manage cart items |
| 🧾 Order Preview | Review order before confirmation |
| 💰 Order Protection | Additional confirmation above ₹2,000 |
| 📦 Order Tracking | Track order status and estimated delivery |
| ❌ Cancellation | Cancel eligible orders |
| 🔄 Order Simulation | Simulate the order lifecycle |

## 🛠️ Tech Stack

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,fastapi,react,vite,sqlite,git,github" />
</p>

- **Frontend:** React + Vite
- **Backend:** Python + FastAPI
- **Database:** SQLite
- **MCP Integration:** Python MCP SDK
- **Version Control:** Git & GitHub

## 🏗️ Project Architecture

```text
Twiggy Genie
│
├── frontend/          # React web application
│   └── src/           # UI components and application logic
│
├── backend/           # FastAPI backend
│   ├── auth.py        # Authentication
│   ├── commerce.py    # Food ordering operations
│   ├── main.py        # API application
│   └── mcp_server.py  # MCP server and tools
│
├── data/              # Restaurant and food datasets
│
├── evaluation/        # Local evaluation tests
│
├── README.md
└── ARCHITECTURE.md
```

## 🔌 MCP Tools

The MCP server currently exposes 10 tools:

1. `search_restaurants`
2. `get_restaurant_menu`
3. `get_user_profile`
4. `add_to_cart`
5. `view_cart`
6. `preview_order`
7. `place_order`
8. `track_order`
9. `cancel_order`
10. `simulate_order`

## 🚀 Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/sanya-1612/twiggy-genie.git
cd twiggy-genie
```

### 2. Start the Backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

### 3. Start the MCP Server

Open another terminal:

```powershell
.\.venv\Scripts\python.exe -m backend.mcp_server
```

### 4. Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

### 🌐 Local Development URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://127.0.0.1:8000 |
| MCP Endpoint | http://127.0.0.1:8001/mcp |

## 🧪 Evaluation

Run the local evaluation suite:

```powershell
.\.venv\Scripts\python.exe evaluation/evaluate.py
```

The current local evaluation script contains 31 checks. These are project-level checks, not an official challenge score.

## 🔒 Safety & Validation

- Dietary preference validation
- Allergen restriction checks
- Restaurant availability validation
- Order total verification
- Additional confirmation for large orders
- Order preview confirmation before placement

## 🚧 Current Development Status

- [x] Authentication and user profiles
- [x] Restaurant and menu search
- [x] Cart management
- [x] Order preview and placement
- [x] Order tracking and lifecycle simulation
- [x] MCP server with 10 tools
- [x] Local evaluation suite
- [ ] Full frontend-to-MCP integration
- [ ] LLM-powered conversational agent
- [ ] Public application deployment

## 🎯 Project Goal

To build a convenient food ordering experience that combines web technologies, structured commerce APIs, and MCP-based tool integration.

---

<p align="center">
  Made with 💚 for smarter food ordering
  <br/>
  <strong>🍃 Twiggy Genie</strong>
</p>
