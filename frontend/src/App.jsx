import { useEffect, useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("twiggy_token") || "");
  const [profile, setProfile] = useState(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [diet, setDiet] = useState("veg");
  const [signup, setSignup] = useState(false);
  const [restaurants, setRestaurants] = useState([]);
  const [selected, setSelected] = useState(null);
  const [menu, setMenu] = useState([]);
  const [cart, setCart] = useState(null);
  const [messages, setMessages] = useState([
    { from: "bot", text: "Hi! I'm Twiggy Genie - Tell me what you'd like to eat. Try: Find veg restaurants in Bengaluru." }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(null);
  const [largeConfirm, setLargeConfirm] = useState(false);
  const [orderId, setOrderId] = useState(localStorage.getItem("twiggy_order_id") || "");
  const [orderEta, setOrderEta] = useState(null);

  async function request(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    if (token) headers.Authorization = `Bearer ${token}`;
    const response = await fetch(API + path, { ...options, headers });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || data.message || "Request failed");
    return data;
  }

  useEffect(() => {
    if (token) {
      request("/api/me")
        .then(setProfile)
        .catch(() => {
          localStorage.removeItem("twiggy_token");
          setToken("");
        });
    }
  }, [token]);

  async function authenticate(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const path = signup ? "/api/auth/signup" : "/api/auth/login";
      const body = signup
        ? { name, email, password, city, diet, allergens: [], budget: 500 }
        : { email, password };
      const result = await request(path, {
        method: "POST",
        body: JSON.stringify(body),
        headers: {}
      });
      localStorage.setItem("twiggy_token", result.token);
      setToken(result.token);
      addMessage("bot", "Welcome to Twiggy Genie! - Let's find something delicious.");
    } catch (err) {
      alert(err.message);
    } finally {
      setBusy(false);
    }
  }

  function addMessage(from, text) {
    setMessages(prev => [...prev, { from, text }]);
  }

  async function searchRestaurants(place = city, veg = false) {
    const params = new URLSearchParams({ city: place, open_only: "true" });
    if (veg) params.set("veg_only", "true");
    const data = await request(`/restaurants?${params}`);
    setRestaurants(data.restaurants || []);
    setSelected(null);
    setMenu([]);
    return data.restaurants || [];
  }

  async function openMenu(restaurant) {
    const data = await request(`/restaurants/${restaurant.id}/menu`);
    setSelected(data.restaurant);
    setMenu(data.menu || []);
    addMessage("bot", `Here is the menu at ${data.restaurant.name}. Choose a dish to add it to your cart.`);
  }

  async function refreshCart() {
    const data = await request("/api/cart");
    setCart(data);
    return data;
  }

  async function addDish(dish) {
    try {
      const result = await request("/api/cart/add", {
        method: "POST",
        body: JSON.stringify({ dish_id: dish.id, quantity: 1 })
      });
      setCart(result.cart);
      addMessage("bot", `${dish.name} added to your cart. Your cart total is INR ${result.cart.total}.`);
    } catch (err) {
      addMessage("bot", `Could not add ${dish.name}: ${err.message}`);
    }
  }

  async function showCart() {
    const data = await refreshCart();
    if (!data.items?.length) addMessage("bot", "Your cart is empty. Choose a restaurant and add some food!");
    else addMessage("bot", `Your cart has ${data.items.length} item(s). Total: INR ${data.total}.`);
  }

  async function checkout() {
    const data = await request("/api/orders/preview", {
      method: "POST",
      body: JSON.stringify({ large_order_confirmed: largeConfirm })
    });
    if (data.requires_extra_confirmation) {
      setPreview(data);
      addMessage("bot", `Your order total is ?${data.total}, above INR 2,000. Please confirm this larger order before continuing.`);
      return;
    }
    setPreview(data);
    addMessage("bot", `Order preview ready at ${data.restaurant}. Total: INR ${data.total}. Please review and confirm below.`);
  }

  async function placeOrder() {
    if (!preview?.confirmation_id) return;
    const data = await request("/api/orders/place", {
      method: "POST",
      body: JSON.stringify({ confirmation_id: preview.confirmation_id })
    });
    setOrderId(data.order_id);
    localStorage.setItem("twiggy_order_id", data.order_id);
    setOrderEta(data.estimated_delivery_at || null);
    setPreview(null);
    setLargeConfirm(false);
    await refreshCart();
    addMessage("bot", `Your order has been placed successfully! - Order ID: ${data.order_id}.`);
  }

  async function handleCommand(raw) {
    const text = raw.trim();
    const lower = text.toLowerCase();
    addMessage("user", text);
    setInput("");
    setBusy(true);

    try {
      if (/logout/.test(lower)) {
        localStorage.removeItem("twiggy_token");
        setToken("");
        setProfile(null);
        return;
      }

      if (/cart|basket/.test(lower)) {
        await showCart();
      } else if (/checkout|preview|place order|order now/.test(lower)) {
        await checkout();
      } else if (/track/.test(lower) && orderId) {
        const data = await request(`/api/orders/${orderId}`);
        addMessage("bot", `Order status: ${data.status}. Order ID: ${data.id}. Estimated delivery: ${data.estimated_delivery_at ? new Date(data.estimated_delivery_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "Not available"}. Time remaining: ${data.eta_minutes_remaining ?? "Not available"} minutes.`);
      } else if (/menu/.test(lower) && restaurants.length) {
        const match = restaurants.find(r => lower.includes(r.name.toLowerCase()));
        await openMenu(match || restaurants[0]);
      } else if (/add|want|order/.test(lower) && menu.length) {
        const dish = menu.find(d => lower.includes(d.name.toLowerCase()));
        if (dish) await addDish(dish);
        else addMessage("bot", "I couldn't identify that dish in the current menu. Please choose it from the menu.");
      } else if (/restaurant|food|eat|hungry|find|show/.test(lower)) {
        const cities = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
        const foundCity = cities.find(c => lower.includes(c.toLowerCase())) || profile?.city || city;
        const veg = /veg|vegetarian/.test(lower) && !/non.?veg/.test(lower);
        const results = await searchRestaurants(foundCity, veg);
        addMessage("bot", `I found ${results.length} open restaurants in ${foundCity}${veg ? " with vegetarian dishes" : ""}. Select one to see its menu.`);
      } else {
        addMessage("bot", "I can help you find restaurants, view menus, add food to your cart, preview orders and track your latest order. Try: Find veg restaurants in Bengaluru.");
      }
    } catch (err) {
      addMessage("bot", `Sorry, ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  if (!token || !profile) {
    return (
      <div className="auth-page">
        <div className="auth-card">
          <div className="brand-mark">TG</div>
          <h1>twiggy<span>genie</span></h1>
          <p className="muted">Your intelligent food ordering companion.</p>
          <form onSubmit={authenticate}>
            {signup && <input placeholder="Your name" value={name} onChange={e => setName(e.target.value)} required />}
            <input type="email" placeholder="Email address" value={email} onChange={e => setEmail(e.target.value)} required />
            <input type="password" placeholder="Password (minimum 8 characters)" value={password} onChange={e => setPassword(e.target.value)} minLength={8} required />
            {signup && <>
              <select value={city} onChange={e => setCity(e.target.value)}>
                {["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"].map(c => <option key={c}>{c}</option>)}
              </select>
              <select value={diet} onChange={e => setDiet(e.target.value)}>
                <option value="veg">Vegetarian</option>
                <option value="nonveg">Non-vegetarian</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="jain">Jain</option>
              </select>
            </>}
            <button className="primary full" disabled={busy}>{busy ? "Please wait..." : signup ? "Create account" : "Login"}</button>
          </form>
          <p className="switch-auth">
            {signup ? "Already registered?" : "New to Twiggy Genie?"}
            <button onClick={() => setSignup(!signup)}>{signup ? " Login" : " Create account"}</button>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">TG · twiggy<span>genie</span></div>
        <div className="user-area">
          <span>{profile.name || "Food lover"} · {profile.city}</span>
          <button className="outline small" onClick={() => { localStorage.removeItem("twiggy_token"); setToken(""); setProfile(null); }}>Logout</button>
        </div>
      </header>

      <main className="workspace">
        <section className="chat-panel">
          <div className="chat-heading">
            <div><span className="online-dot"></span><strong>Your Food Genie</strong><p>Ask naturally. I'll handle the rest.</p></div>
            <span className="leaf-icon">🌿</span>
          </div>
          <div className="messages">
            {messages.map((m, i) => (
              <div className={`message ${m.from}`} key={i}>
                {m.from === "bot" && <span className="avatar">TG</span>}
                <div className="bubble">{m.text}</div>
              </div>
            ))}
            {busy && <div className="typing">Twiggy is thinking...</div>}
          </div>
          <div className="suggestions">
            {["Find veg restaurants", "Show my cart", "Checkout"].map(s => <button key={s} onClick={() => handleCommand(s)}>{s}</button>)}
          </div>
          <form className="chat-input" onSubmit={e => { e.preventDefault(); if (input.trim()) handleCommand(input); }}>
            <input value={input} onChange={e => setInput(e.target.value)} placeholder="Tell Twiggy what you're craving..." />
            <button className="send-button" disabled={busy || !input.trim()}>Send</button>
          </form>
        </section>

        <section className="discovery-panel">
          <div className="section-heading">
            <div><p className="eyebrow">DISCOVER SOMETHING DELICIOUS</p><h2>Explore restaurants</h2></div>
            <span className="city-tag">📍 {profile.city}</span>
          </div>
          <div className="filter-row">
            <button className="filter-button" onClick={() => searchRestaurants(profile.city, false)}>All food</button>
            <button className="filter-button" onClick={() => searchRestaurants(profile.city, true)}>🌱 Vegetarian</button>
          </div>

          {restaurants.length > 0 && <div className="restaurant-grid">
            {restaurants.map(r => (
              <button className={`restaurant-card ${selected?.id === r.id ? "selected" : ""}`} key={r.id} onClick={() => openMenu(r)}>
                <div className="restaurant-art">🍽️</div>
                <div className="restaurant-info"><strong>{r.name}</strong><span>{r.cuisine} · Rating {r.rating}</span><small>{r.city}</small></div>
                <span className="arrow">›</span>
              </button>
            ))}
          </div>}

          {selected && <div className="menu-section">
            <div className="menu-title"><div><p className="eyebrow">NOW SERVING</p><h3>{selected.name}</h3></div><span className="open-label">Open</span></div>
            {menu.map(d => (
              <div className="dish-row" key={d.id}>
                <div className="dish-symbol">{d.veg_type === "veg" ? "VEG" : "NON-VEG"}</div>
                <div className="dish-info"><strong>{d.name}</strong><span>INR {d.price} · {d.prep_minutes} min · Rating {d.rating}</span></div>
                <button className="add-button" onClick={() => addDish(d)}>+ Add</button>
              </div>
            ))}
          </div>}

          {cart && <div className="cart-section">
            <div className="menu-title"><h3>Your cart</h3><strong>INR {cart.total}</strong></div>
            {cart.items?.map((item, i) => <div className="cart-line" key={item.dish_id || i}>
              <span>{item.name || item.dish_name || item.dish_id} × {item.quantity}</span>
              <strong>INR {item.subtotal ?? item.price ?? ""}</strong>
            </div>)}
            <button className="primary full" onClick={checkout}>Review order</button>
          </div>}

          {preview && <div className="preview-card">
            <p className="eyebrow">ORDER REVIEW</p>
            {preview.requires_extra_confirmation ? <>
              <h3>Additional confirmation required</h3>
              <p>{preview.message}</p>
              <button className="primary full" onClick={async () => { setLargeConfirm(true); try { const data = await request("/api/orders/preview", { method: "POST", body: JSON.stringify({ large_order_confirmed: true }) }); setPreview(data); } catch(e) { addMessage("bot", e.message); } }}>I confirm this large order</button>
            </> : <>
              <h3>{preview.restaurant}</h3>
              {preview.items?.map((item, i) => <div className="cart-line" key={i}><span>{item.name} × {item.quantity}</span><strong>INR {item.subtotal}</strong></div>)}
              <div className="total-line"><span>Total</span><strong>INR {preview.total}</strong></div>
              <p className="muted">Your order will only be placed after you confirm.</p>
              <button className="primary full" onClick={placeOrder}>Confirm & place order</button>
            </>}
          </div>}

          {orderId && <div className="order-success"><span>✓</span><div><strong>Order placed!</strong><p>Your order ID: {orderId}</p>{orderEta && <p>Estimated delivery: {new Date(orderEta).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</p>}</div></div>}
        </section>
      </main>
      <footer>Made with - Twiggy Genie · Smart food ordering</footer>
    </div>
  );
}















