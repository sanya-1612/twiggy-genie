from backend.commerce import router as commerce_router
from pathlib import Path
import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend.auth import router as auth_router

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering backend",
    version="1.0.0"
)

# Allow our React frontend to connect later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(commerce_router)
# Find the dataset folder
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "twiggy_genie_v1"

# Load original dataset
with open(DATA_DIR / "restaurants.json", encoding="utf-8") as f:
    restaurants = json.load(f)

with open(DATA_DIR / "dishes.json", encoding="utf-8") as f:
    dishes = json.load(f)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API!",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "restaurants_loaded": len(restaurants),
        "dishes_loaded": len(dishes)
    }


@app.get("/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool = False,
    max_price: int | None = Query(default=None, ge=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    open_only: bool = True
):
    results = []

    for restaurant in restaurants:

        # Filter by city
        if city and restaurant["city"].lower() != city.lower():
            continue

        # Filter by cuisine
        if cuisine and cuisine.lower() not in restaurant["cuisine"].lower():
            continue

        # Closed restaurants cannot take orders
        if open_only and not restaurant["is_open"]:
            continue

        # Filter by rating
        if min_rating is not None:
            if restaurant["rating"] < min_rating:
                continue

        # Get dishes belonging to this restaurant
        restaurant_dishes = [
            dish for dish in dishes
            if dish["restaurant_id"] == restaurant["id"]
        ]

        # Vegetarian filter
        if veg_only:
            restaurant_dishes = [
                dish for dish in restaurant_dishes
                if dish["veg_type"] == "veg"
            ]

        # Price filter
        if max_price is not None:
            restaurant_dishes = [
                dish for dish in restaurant_dishes
                if dish["price"] <= max_price
            ]

        if not restaurant_dishes:
            continue

        results.append(restaurant)

    return {
        "count": len(results),
        "restaurants": results
    }


@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):

    restaurant = next(
        (r for r in restaurants if r["id"] == restaurant_id),
        None
    )

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = [
        dish for dish in dishes
        if dish["restaurant_id"] == restaurant_id
    ]

    return {
        "restaurant": restaurant,
        "menu_count": len(menu),
        "menu": menu
    }
