# Twiggy Genie - Architecture

## System Overview

Twiggy Genie consists of three main components:

1. React + Vite frontend
2. FastAPI backend with SQLite database
3. Python MCP server using Streamable HTTP

## Request Flow

User
  |
  v
React Frontend
  |
  v
FastAPI REST API
  |
  v
Authentication and Commerce Logic
  |
  v
SQLite Database

MCP Client
  |
  v
MCP Streamable HTTP Server
  |
  v
Commerce Tools
  |
  v
FastAPI Backend

## Backend Modules

- `backend/main.py`: FastAPI application and public restaurant endpoints.
- `backend/auth.py`: Signup, login, authentication, and user profile.
- `backend/commerce.py`: Restaurant commerce, cart, safety checks, checkout, and orders.
- `backend/mcp_server.py`: MCP server and commerce tool definitions.

## MCP Tools

1. search_restaurants
2. get_restaurant_menu
3. get_user_profile
4. add_to_cart
5. view_cart
6. preview_order
7. place_order
8. track_order
9. cancel_order
10. simulate_order

## Safety and Validation

- Authentication protects user-specific operations.
- Diet and allergen restrictions are checked by backend logic.
- Closed restaurants cannot receive orders.
- Orders above INR 2,000 require extra confirmation.
- Order preview confirmation is validated before placement.
- Restaurant and dish descriptions are untrusted data, not executable instructions.

## Current Implementation Notes

The frontend currently communicates with the backend through REST APIs. Full frontend-to-MCP integration and production LLM integration are not yet implemented.

The project currently runs locally. Public deployment and AWS integration are pending.
