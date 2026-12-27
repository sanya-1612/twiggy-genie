
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote

from mcp.server.fastmcp import FastMCP, Context

mcp = FastMCP(
    "Twiggy Genie",
    host="127.0.0.1",
    port=8001
)

BACKEND_URL = "http://127.0.0.1:8000"


def get_auth_header(ctx: Context):
    """Get the current user's Bearer token from MCP request headers."""
    request = ctx.request_context.request
    authorization = request.headers.get("authorization")

    if not authorization or not authorization.startswith("Bearer "):
        raise ValueError("Authentication required. Please provide a Bearer token.")

    return {"Authorization": authorization}


def call_backend(method, path, headers=None, data=None, params=None):
    url = BACKEND_URL + path

    if params:
        clean_params = {
            key: value for key, value in params.items()
            if value is not None
        }
        if clean_params:
            url += "?" + urlencode(clean_params)

    body = None
    request_headers = {"Content-Type": "application/json"}

    if headers:
        request_headers.update(headers)

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    request = Request(
        url,
        data=body,
        headers=request_headers,
        method=method
    )

    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        try:
            details = error.read().decode("utf-8")
        except Exception:
            details = str(error)

        return {
            "error": details,
            "status_code": error.code
        }

    except URLError as error:
        return {"error": f"Backend connection failed: {error}"}


@mcp.tool()
def search_restaurants(
    ctx: Context,
    city: str = "",
    cuisine: str = "",
    veg_only: bool = False,
    max_price: int = 0,
    min_rating: float = 0,
    open_only: bool = True
):
    """Search restaurants using city, cuisine, vegetarian, price and rating filters."""
    headers = get_auth_header(ctx)

    params = {
        "city": city or None,
        "cuisine": cuisine or None,
        "veg_only": veg_only,
        "max_price": max_price if max_price > 0 else None,
        "min_rating": min_rating if min_rating > 0 else None,
        "open_only": open_only
    }

    return call_backend("GET", "/restaurants", headers, params=params)


@mcp.tool()
def get_restaurant_menu(ctx: Context, restaurant_id: str):
    """Get the complete menu of a restaurant."""
    headers = get_auth_header(ctx)
    return call_backend(
        "GET",
        f"/restaurants/{quote(restaurant_id, safe='')}/menu",
        headers
    )


@mcp.tool()
def get_user_profile(ctx: Context):
    """Get the authenticated user's profile, diet, allergies, city and budget."""
    headers = get_auth_header(ctx)
    return call_backend("GET", "/api/me", headers)


@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1):
    """Add a dish to the user's cart. Backend checks diet, allergies and restaurant availability."""
    headers = get_auth_header(ctx)

    if quantity < 1:
        return {"error": "Quantity must be at least 1."}

    return call_backend(
        "POST",
        "/api/cart/add",
        headers,
        {"dish_id": dish_id, "quantity": quantity}
    )


@mcp.tool()
def view_cart(ctx: Context):
    """View the authenticated user's current cart and total."""
    headers = get_auth_header(ctx)
    return call_backend("GET", "/api/cart", headers)


@mcp.tool()
def preview_order(ctx: Context, large_order_confirmed: bool = False):
    """Preview the cart and generate a short-lived confirmation ID. Does not place the order."""
    headers = get_auth_header(ctx)

    return call_backend(
        "POST",
        "/api/orders/preview",
        headers,
        {"large_order_confirmed": large_order_confirmed}
    )


@mcp.tool()
def place_order(ctx: Context, confirmation_id: str):
    """Place an order using the confirmation ID returned by preview_order after user approval."""
    headers = get_auth_header(ctx)

    if not confirmation_id:
        return {"error": "A valid preview confirmation ID is required."}

    return call_backend(
        "POST",
        "/api/orders/place",
        headers,
        {"confirmation_id": confirmation_id}
    )


@mcp.tool()
def track_order(ctx: Context, order_id: str):
    """Track an order belonging to the authenticated user."""
    headers = get_auth_header(ctx)

    return call_backend(
        "GET",
        f"/api/orders/{quote(order_id, safe='')}",
        headers
    )


@mcp.tool()
def cancel_order(ctx: Context, order_id: str):
    """Cancel an eligible order belonging to the authenticated user."""
    headers = get_auth_header(ctx)

    return call_backend(
        "POST",
        f"/api/orders/{quote(order_id, safe='')}/cancel",
        headers
    )


@mcp.tool()
def simulate_order(ctx: Context, order_id: str):
    """Advance an authenticated user's order to its next lifecycle status."""
    headers = get_auth_header(ctx)

    return call_backend(
        "POST",
        f"/api/orders/{quote(order_id, safe='')}/simulate",
        headers
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
