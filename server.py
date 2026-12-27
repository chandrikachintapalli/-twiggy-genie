"""REST API over the same functions the MCP tools use."""
import hashlib, json, secrets, time
from types import SimpleNamespace as NS
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import app as core
app = core.app

class Login(BaseModel):
    email: str = Field(min_length=3); password: str = Field(min_length=8)
class Signup(Login): profile: core.Profile
class Item(BaseModel): dish_id: str; quantity: int = 1
class Place(BaseModel): confirmation_id: str; confirm_high_value: bool = False

def pw(p, salt): return hashlib.scrypt(p.encode(), salt=salt, n=2**14, r=8, p=1)
def session(c, uid):
    t = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sessions VALUES(?,?,?)", (hashlib.sha256(t.encode()).hexdigest(), uid, time.time()+86400))
    return {"token": t}
def ctx(req):
    if not core.token_user(req.headers.get("authorization","")): raise HTTPException(401, "Unauthorized")
    return NS(request_context=NS(request=req))
def uid(req): ctx(req); return core.token_user(req.headers["authorization"])

@app.exception_handler(ValueError)
def bad(_, e): return JSONResponse({"detail": str(e)}, 400)

@app.post("/api/auth/signup")
def signup(b: Signup):
    with core.db() as c:
        if c.execute("SELECT 1 FROM accounts WHERE email=?", (b.email.lower(),)).fetchone(): raise ValueError("Email already registered")
        u, salt = secrets.token_hex(16), secrets.token_bytes(16)
        c.execute("INSERT INTO accounts VALUES(?,?,?,?)", (b.email.lower(), u, salt, pw(b.password,salt)))
        core.put(c,"users",u,b.profile.model_dump())
        return session(c,u)

@app.post("/api/auth/login")
def login(b: Login):
    with core.db() as c:
        r = c.execute("SELECT uid,salt,pw FROM accounts WHERE email=?", (b.email.lower(),)).fetchone()
        if not r or not secrets.compare_digest(pw(b.password,r[1]), r[2]): raise HTTPException(401, "Wrong email or password")
        return session(c,r[0])

@app.get("/api/profile")
def profile(req: Request):
    u = uid(req)
    with core.db() as c: return core.get(c,"users",u)

@app.put("/api/profile")
def update(p: core.Profile, req: Request):
    u = uid(req)
    with core.db() as c:
        core.put(c,"users",u,p.model_dump()); c.execute("DELETE FROM confirms WHERE uid=?", (u,))
    return p

@app.get("/api/restaurants")
def restaurants(req: Request, cuisine: str = "", max_eta_min: int = 999):
    return core.search_restaurants(ctx(req), cuisine, max_eta_min)
@app.get("/api/restaurants/{rid}")
def restaurant(rid: str, req: Request):
    ctx(req)
    with core.db() as c: r = core.get(c,"restaurants",rid)
    if not r: raise HTTPException(404, "Unknown restaurant")
    return r
@app.get("/api/restaurants/{rid}/menu")
def menu(rid: str, req: Request, max_price: float = 100000, max_eta_min: int = 999):
    return core.get_menu(ctx(req), rid, max_price, max_eta_min)
@app.get("/api/cart")
def cart(req: Request): return core.view_cart(ctx(req))
@app.post("/api/cart/items")
def item(b: Item, req: Request): return core.add_to_cart(ctx(req), b.dish_id, b.quantity)
@app.post("/api/orders/preview")
def preview(req: Request): return core.preview_order(ctx(req))
@app.post("/api/orders")
def place(b: Place, req: Request): return core.place_order(ctx(req), b.confirmation_id, b.confirm_high_value)
@app.get("/api/orders/{oid}")
def track(oid: str, req: Request): return core.track_order(ctx(req), oid)
@app.post("/api/orders/{oid}/cancel")
def cancel(oid: str, req: Request): return core.cancel_order(ctx(req), oid)

# The MCP mount at "/" must stay last or it hides the routes above.
app.router.routes.sort(key=lambda r: getattr(r, "path", None) in ("", "/"))
