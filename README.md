***# Twiggy Genie 🍃***



***\*\*Twiggy Genie\*\* is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage carts, and place and track food orders.***



***## Features***



***- User registration and login***

***- User profile management***

***- Restaurant search and filtering***

***- Restaurant menu browsing***

***- Vegetarian and dietary preference support***

***- Allergen and food safety checks***

***- Add items to cart and view cart***

***- Order preview and confirmation***

***- Large-order confirmation for orders above ₹2,000***

***- Order placement and tracking***

***- Order cancellation***

***- Order status simulation***

***- MCP server with 10 tools***

***- Local evaluation script with 31 checks***



***## Technology Stack***



***| Component | Technology |***

***|---|---|***

***| Frontend | React + Vite |***

***| Backend | Python + FastAPI |***

***| Database | SQLite |***

***| MCP | Python MCP SDK |***

***| Evaluation | Python |***



***## Project Structure***



***```text***

***twiggy-genie/***

***├── backend/***

***│   ├── auth.py***

***│   ├── commerce.py***

***│   ├── main.py***

***│   └── mcp\_server.py***

***├── data/***

***├── evaluation/***

***│   └── evaluate.py***

***├── frontend/***

***├── ARCHITECTURE.md***

***└── README.md***

***```***



***## Run Locally***



***### 1. Start Backend***



***```powershell***

***.\\.venv\\Scripts\\python.exe -m uvicorn backend.main:app --reload***

***```***



***Backend URL: `http://127.0.0.1:8000`***



***### 2. Start MCP Server***



***```powershell***

***.\\.venv\\Scripts\\python.exe -m backend.mcp\_server***

***```***



***MCP endpoint: `http://127.0.0.1:8001/mcp`***



***### 3. Start Frontend***



***Open a new terminal:***



***```powershell***

***cd frontend***

***npm run dev***

***```***



***Frontend URL: `http://localhost:5173`***



***## MCP Tools***



***The MCP server currently exposes these 10 tools:***



***1. `search\_restaurants`***

***2. `get\_restaurant\_menu`***

***3. `get\_user\_profile`***

***4. `add\_to\_cart`***

***5. `view\_cart`***

***6. `preview\_order`***

***7. `place\_order`***

***8. `track\_order`***

***9. `cancel\_order`***

***10. `simulate\_order`***



***## Evaluation***



***Run the local evaluation script:***



***```powershell***

***.\\.venv\\Scripts\\python.exe evaluation/evaluate.py***

***```***



***The local evaluation suite contains 31 checks. Its result is a local project test result, not an official challenge score.***



***## Current Limitations***



***- The frontend assistant currently uses rule-based command handling rather than a connected large language model.***

***- The frontend currently communicates directly with the REST API; full frontend-to-MCP integration remains pending.***

***- Public deployment and AWS integration are not configured yet.***



***## Project Status***



***Twiggy Genie has a working local frontend, backend, authentication, commerce flow, order lifecycle simulation, and MCP server.***



***\*\*Note:\*\* This project is currently configured for local development. Public deployment and external cloud services have not been set up.***

