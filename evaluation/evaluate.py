import json
import urllib.request
import urllib.error
import urllib.parse
import sys

BASE = "http://127.0.0.1:8000"
passed = 0
failed = 0

def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"PASS: {name}")
    else:
        failed += 1
        print(f"FAIL: {name}")

def request(path, method="GET", data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(BASE + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode())
        except Exception:
            return e.code, {}

print("\n=== TWIGGY GENIE EVALUATION ===\n")

# Public API tests
s, d = request("/")
check("01 API root responds", s == 200)
check("02 API root status running", d.get("status") == "running")

s, d = request("/health")
check("03 Health endpoint responds", s == 200)
check("04 Health reports healthy", d.get("status") == "healthy")
check("05 Restaurants dataset loaded", d.get("restaurants_loaded", 0) > 0)
check("06 Dishes dataset loaded", d.get("dishes_loaded", 0) > 0)

s, d = request("/restaurants")
restaurants = d.get("restaurants", [])
check("07 Restaurant search responds", s == 200)
check("08 Restaurant results is a list", isinstance(restaurants, list))
check("09 Restaurant count matches results", d.get("count") == len(restaurants))
check("10 Restaurant results contain names", all(r.get("name") for r in restaurants))

s, d = request("/restaurants?open_only=true")
open_restaurants = d.get("restaurants", [])
check("11 Open restaurant filter responds", s == 200)
check("12 Open filter excludes closed restaurants", all(r.get("is_open") for r in open_restaurants))

s, d = request("/restaurants?veg_only=true")
check("13 Vegetarian restaurant filter responds", s == 200)
check("14 Veg filter returns valid restaurant records",
      all(r.get("id") and r.get("name") for r in d.get("restaurants", [])))

s, d = request("/restaurants?max_price=0")
check("15 Price filter responds", s == 200)
check("16 Price filter returns valid structure", isinstance(d.get("restaurants"), list))

s, d = request("/restaurants?min_rating=4")
check("17 Rating filter responds", s == 200)
check("18 Rating filter respects minimum",
      all(r.get("rating", 0) >= 4 for r in d.get("restaurants", [])))

s, d = request("/restaurants/INVALID_RESTAURANT_ID/menu")
check("19 Invalid restaurant returns 404", s == 404)

# Isolated evaluation account
s, d = request("/api/eval/token", "POST", {
    "diet": "veg",
    "allergens": [],
    "city": "Bengaluru",
    "budget": 1000
})
token = d.get("token")
check("20 Evaluation token created", s == 200 and bool(token))

if token:
    s, profile = request("/api/me", token=token)
    check("21 Authenticated profile responds", s == 200)
    check("22 Evaluation profile has veg diet", profile.get("diet") == "veg")
    check("23 Evaluation profile has city", profile.get("city") == "Bengaluru")

    s, cart = request("/api/cart", token=token)
    check("24 Evaluation cart endpoint responds", s == 200)
    check("25 Evaluation cart has valid structure",
          isinstance(cart, dict) and ("items" in cart or "total" in cart))

    # Test menu and add a vegetarian dish to the isolated evaluation cart.
    s, search = request("/restaurants?city=Bengaluru&veg_only=true")
    candidates = search.get("restaurants", [])
    chosen = None
    menu_data = None

    for restaurant in candidates:
        ms, md = request("/restaurants/" + urllib.parse.quote(restaurant["id"], safe="") + "/menu")
        if ms == 200:
            dish = next((x for x in md.get("menu", [])
                         if x.get("veg_type") == "veg"), None)
            if dish:
                chosen = dish
                menu_data = md
                break

    check("26 Bengaluru vegetarian menu found", chosen is not None)

    if chosen:
        s, result = request("/api/cart/add", "POST",
                            {"dish_id": chosen["id"], "quantity": 1}, token)
        check("27 Vegetarian dish can be added", s == 200)

        s, cart = request("/api/cart", token=token)
        check("28 Cart contains added dish", s == 200 and len(cart.get("items", [])) > 0)

        s, preview = request("/api/orders/preview", "POST",
                             {"large_order_confirmed": False}, token)
        check("29 Order preview responds", s == 200)
        check("30 Preview does not place an order",
              "confirmation_id" in preview or preview.get("requires_extra_confirmation") is True)
    else:
        check("27 Vegetarian dish can be added", False)
        check("28 Cart contains added dish", False)
        check("29 Order preview responds", False)
        check("30 Preview does not place an order", False)

    s, d = request("/api/me")
    check("31 Protected profile rejects missing token", s in (401, 403))

else:
    for n in range(21, 32):
        check(f"{n:02d} Authenticated test skipped: no token", False)

print("\n==============================")
print(f"TOTAL: {passed + failed} | PASSED: {passed} | FAILED: {failed}")
print(f"SUCCESS RATE: {passed * 100 / max(1, passed + failed):.1f}%")
print("==============================")

sys.exit(1 if failed else 0)

