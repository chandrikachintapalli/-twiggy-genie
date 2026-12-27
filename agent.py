"""Rule-based planner. call(tool, args) runs an MCP tool. It never calls place_order."""
import re
FOODS = ["paneer","chicken","prawn","egg","fried rice","biryani","curry","dosa","noodles","paratha","idli","thali","salad"]
DESSERTS = ["brownie","custard","gulab jamun","rasmalai","chikki"]
NUM = {"one":1,"two":2,"three":3,"four":4,"five":5}

def run(text, call):
    t = text.lower()

    # READ-ONLY FOOD INFORMATION REQUESTS
    info_request = re.search(
        r"\b(allergens?|ingredients?|dietary|nutrition|"
        r"contains?|contain|suitable|information|details)\b",
        t
    )

    if info_request:
        cart = call("view_cart", {})
        items = cart.get("items", [])

        if not items:
            return dict(
                kind="info",
                message="Your cart is empty. Add a dish first."
            )

        # Find the dish mentioned by the user.
        selected = None

        for item in items:
            base_name = item["name"].split(" (")[0].lower()
            if base_name in t:
                selected = item
                break

        # If only one dish exists, use that dish.
        if selected is None and len(items) == 1:
            selected = items[0]

        if selected is None:
            return dict(
                kind="clarify",
                message="Which dish in your cart would you like information about?"
            )

        menu = call(
            "get_menu",
            {"restaurant_id": cart["restaurant_id"]}
        )

        dish = next(
            (d for d in menu["dishes"]
             if d["id"] == selected["dish_id"]),
            None
        )

        if dish is None:
            return dict(
                kind="info",
                message="I cannot retrieve the dietary information for this dish."
            )

        allergens = dish.get("allergens")

        if not isinstance(allergens, list):
            allergen_text = "Not available"
        elif allergens:
            allergen_text = ", ".join(allergens)
        else:
            allergen_text = "None listed"

        return dict(
            kind="info",
            message=(
                f"Dish: {dish['name']}\n"
                f"Dietary type: {dish.get('type', 'Not available')}\n"
                f"Jain friendly: {dish.get('jain', 'Not available')}\n"
                f"Allergens: {allergen_text}\n"
                "This is information from the menu dataset."
            )
        )
    q = re.search(r"\b(?:order|add|for|it)\s+(\d+|one|two|three|four|five)\b", t)
    qty = int(NUM.get(q[1], q[1])) if q else 1
    if re.search(r"\b(swap|replace)\b", t):
        cart = call("view_cart", {})
        hit = [i for i in cart["items"] if any(w in i["name"].lower() for w in re.findall(r"[a-z]{4,}", t))] or cart["items"]
        if len(hit) != 1: return dict(kind="clarify", message="Which cart item should I swap?")
        old = hit[0]
        menu = call("get_menu", {"restaurant_id": cart["restaurant_id"]})["dishes"]
        level = next(d["spice_level"] for d in menu if d["id"] == old["dish_id"])
        base = old["name"].split(" (")[0]
        other = [d for d in menu if d["name"].split(" (")[0] != base and ("less spicy" not in t or d["spice_level"] < level)]
        if not other: return dict(kind="alternative", message="No suitable replacement here. Keep the current dish?")
        new = max(other, key=lambda d: (len(set(d["name"].split()) & set(base.split())), d["rating"]))
        call("add_to_cart", {"dish_id": new["id"], "quantity": old["qty"]})
        call("add_to_cart", {"dish_id": old["dish_id"], "quantity": 0})
        return dict(kind="order", preview=call("preview_order", {}), message=f"Swapped {old['name']} for {new['name']}. Confirm?")
    if "make it" in t:
        cart = call("view_cart", {})["items"]
        if len(cart) != 1: return dict(kind="clarify", message="Which dish do you mean?")
        call("add_to_cart", {"dish_id": cart[0]["dish_id"], "quantity": qty})
        return dict(kind="order", preview=call("preview_order", {}), message="Updated. Confirm?")
            # RESTAURANT DISCOVERY REQUESTS
    if re.search(r"\b(restaurants?|places to eat)\b", t) and re.search(
        r"\b(find|show|list|search|suggest|recommend)\b", t
    ):
        result = call("search_restaurants", {})
        restaurants = result.get("restaurants", [])

        if not restaurants:
            return dict(
                kind="info",
                message="No suitable open restaurants found in your city."
            )

        lines = [
            f"{i}. {r['name']} | ETA: {r['eta_min']} min | ID: {r['id']}"
            for i, r in enumerate(restaurants, 1)
        ]

        return dict(
            kind="info",
            message=(
                "Here are open restaurants with dishes matching "
                "your diet and allergen preferences:\n"
                + "\n".join(lines)
            )
        )
    foods = [f for f in FOODS if re.search(rf"\b{f}", t)]
    dessert, spicy = "dessert" in t, "spicy" in t
    cuisine = next((c for c in ["chinese","south indian","north indian"] if c in t), "")
    if not (foods or dessert or spicy or cuisine or re.search(r"lunch|dinner|food|from |hungry", t)):
        return dict(kind="clarify", message="What are you in the mood for, and is there a price limit?")
    price = re.search(r"under\s*₹?\s*(\d+)", t); mins = re.search(r"(\d+)\s*min", t)
    cap = int(price[1]) / qty if price else 100000
    eta = int(mins[1]) if mins else 999
    places = call("search_restaurants", {"max_eta_min": eta})["restaurants"]
    named = [p for p in places if re.search(rf"\b{re.escape(p['name'].lower())}\b", t)]
    if " from " in t and not named:
        return dict(kind="alternative", message="That restaurant is not available. Shall I look elsewhere?")
    if cuisine:
        ids = {p["id"] for p in call("search_restaurants", {"cuisine": cuisine, "max_eta_min": eta})["restaurants"]}
        places = [p for p in places if p["id"] in ids]
    if re.search(r"\badd\b", t):
        current = call("view_cart", {}).get("restaurant_id")
        if current: places, named = [p for p in places if p["id"] == current], []
    for p in named or places:
        menu = call("get_menu", {"restaurant_id": p["id"], "max_eta_min": eta, "max_price": cap})["dishes"]
        hits = [d for d in menu if all(re.search(rf"\b{f}", d["name"].lower()) for f in foods)
                and (not dessert or any(x in d["name"].lower() for x in DESSERTS))
                and (not spicy or d["spice_level"] >= 3)]
        if hits:
            best = max(hits, key=lambda d: d["rating"])
            call("add_to_cart", {"dish_id": best["id"], "quantity": qty})
            return dict(kind="order", preview=call("preview_order", {}),
                        message=f"{qty} x {best['name']} from {p['name']}. Confirm below to order.")
    return dict(kind="alternative", message="Nothing safe matches that request. Would you like a different dish?")
