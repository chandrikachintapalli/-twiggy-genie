import asyncio, json, os, re
import httpx, streamlit as st
import llm
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
try:
    API = st.secrets["API_URL"]
except Exception:
    API = os.getenv("API_URL", "http://localhost:8000")
st.set_page_config(page_title="Twiggy Genie", layout="wide")
s = st.session_state
s.setdefault("log", [])

async def mcp(name, args):
    async with streamablehttp_client(API+"/mcp", headers={"Authorization":"Bearer "+s.token}) as (r,w,_):
        async with ClientSession(r,w) as c:
            await c.initialize(); return await c.call_tool(name,args)

def tool(name, **args):
    s.log.append(f"Tool: {name} {json.dumps(args) if name!='place_order' else ''}")
    res = asyncio.run(mcp(name,args))
    if res.isError: raise ValueError(res.content[0].text)
    return res.structuredContent

def reply(text):
    t = text.lower()
    dish = re.search(r"\bd\d+\b", t); qty = re.search(r"\b(?:x|qty )(\d+)", t)
    rid = re.search(r"\br\d+\b", t); oid = re.search(r"\bo[0-9a-f]{12}\b", t)
    if oid: return tool("cancel_order" if "cancel" in t else "track_order", order_id="O"+oid[0][1:])
    if dish:
        n = 0 if "remove" in t else int(qty[1]) if qty else 1
        s.pop("preview",None); return tool("add_to_cart", dish_id=dish[0].upper(), quantity=n)
    if rid: return tool("get_menu", restaurant_id=rid[0].upper())
    if re.match(r"(please )?(checkout|place( the| my)? order|order( it| now)?)\W*$", t):
        s.preview = tool("preview_order"); return "Check the preview, then press Confirm order."
    if "cart" in t: return tool("view_cart")
    r = llm.run(text, lambda name, args: tool(name, **args), s.setdefault("history", []))
    s.pop("preview", None)
    if "preview" in r: s.preview = r["preview"]
    return r["message"]

st.title("Twiggy Genie")
with st.sidebar:
    mode = st.radio("Account", ["Log in","Sign up"])
    email = st.text_input("Email"); password = st.text_input("Password", type="password")
    diet = st.selectbox("Diet", ["veg","nonveg","jain","eggetarian"])
    allergens = st.text_input("Allergens, comma separated")
    city = st.selectbox("City", ["Bengaluru","Mumbai","Delhi","Hyderabad","Chennai","Pune"])
    budget = st.number_input("Budget ₹", 100, 10000, 500)
    lat = st.number_input("Delivery latitude (optional)", value=None, format="%.5f")
    lng = st.number_input("Delivery longitude (optional)", value=None, format="%.5f")
    prof = dict(lat=lat, lng=lng, diet=diet, allergens=[a.strip() for a in allergens.split(",") if a.strip()], city=city, budget=budget)
    if st.button(mode):
        body = dict(email=email,password=password) | ({"profile":prof} if mode=="Sign up" else {})
        r = httpx.post(API+("/api/auth/signup" if mode=="Sign up" else "/api/auth/login"), json=body)
        if r.is_success: s.clear(); s.token = r.json()["token"]; s.log = []; st.rerun()
        else: st.error("Could not sign in. Check the email and an 8+ character password.")
    if "token" in s:
        st.success("Connected")
        head = {"Authorization":"Bearer "+s.token}
        st.json(httpx.get(API+"/api/profile", headers=head).json())
        if st.button("Save profile"):
            httpx.put(API+"/api/profile", json=prof, headers=head); s.pop("preview",None); st.rerun()
if "token" not in s: st.info("Log in or sign up to start."); st.stop()
if text := st.chat_input("Find food under ₹300 in 30 min"):
    s.log.append("You: "+text)
    try: s.log.append(reply(text))
    except ValueError as e: s.log.append(str(e))
for m in s.log: st.write(m)
if p := s.get("preview"):
    st.subheader(f"Order preview: ₹{p['total']}, about {p['eta_min']} min"); st.table(p["items"])
    extra = p["needs_extra_confirmation"] and st.checkbox("I approve this amount above my limit")
    if st.button("Confirm order", type="primary", disabled=p["needs_extra_confirmation"] and not extra):
        try:
            o = tool("place_order", confirmation_id=p["confirmation_id"], confirm_high_value=bool(extra))
            s.log.append(f"Order {o['order_id']} placed. Type the ID to track it."); del s.preview
        except ValueError as e: s.log.append(str(e)); del s.preview
        st.rerun()
