"""Synthetic fixtures: these do NOT verify the official dataset."""
import json, os, tempfile
import pytest
from fastapi.testclient import TestClient
import app as core, server

def user(c, **kw):
    p = dict(diet="veg",allergens=["peanut"],city="Pune",budget=500)|kw
    return {"Authorization":"Bearer "+c.post("/api/eval/token",json=p).json()["token"],"Accept":"application/json, text/event-stream"}

def mcp(c,h,name,**a):
    r = c.post("/mcp",headers=h,json=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name=name,arguments=a)))
    return json.loads(r.text.split("data: ")[1])["result"]

def ok(c,h,name,**a):
    r = mcp(c,h,name,**a); assert not r["isError"], r
    return r["structuredContent"]

def test_all_tools(c):
    h = user(c)
    assert ok(c,h,"search_restaurants")["restaurants"]
    assert [d["id"] for d in ok(c,h,"get_menu",restaurant_id="R1")["dishes"]] == ["D1"]
    assert mcp(c,h,"add_to_cart",dish_id="D2")["isError"]
    ok(c,h,"add_to_cart",dish_id="D1"); assert ok(c,h,"view_cart")["total"] == 300
    cid = ok(c,h,"preview_order")["confirmation_id"]
    assert mcp(c,user(c),"place_order",confirmation_id=cid)["isError"]
    oid = ok(c,h,"place_order",confirmation_id=cid)["order_id"]
    assert mcp(c,h,"place_order",confirmation_id=cid)["isError"]
    assert mcp(c,user(c),"track_order",order_id=oid)["isError"]
    assert ok(c,h,"track_order",order_id=oid)["status"] == "PLACED"
    assert ok(c,h,"cancel_order",order_id=oid)["status"] == "CANCELLED"

@pytest.mark.parametrize("change", ["cart","expired","closed","budget"])
def test_blocked(c, change):
    h = user(c, budget=100 if change=="budget" else 500)
    ok(c,h,"add_to_cart",dish_id="D1"); cid = ok(c,h,"preview_order")["confirmation_id"]
    if change=="cart": ok(c,h,"add_to_cart",dish_id="D1",quantity=2)
    with core.db() as d:
        if change=="expired": d.execute("UPDATE confirms SET exp=0")
        r = core.get(d,"restaurants","R1")
        if change=="closed": core.put(d,"restaurants","R1",r|{"open":False})
    assert mcp(c,h,"place_order",confirmation_id=cid)["isError"]
    with core.db() as d: core.put(d,"restaurants","R1",r)

def test_accounts(c):
    p = dict(diet="veg",allergens=[],city="Pune",budget=500); login = dict(email="a@b.in",password="password1")
    assert c.post("/api/auth/signup",json=login|{"profile":p}).status_code == 200
    h = {"Authorization":"Bearer "+c.post("/api/auth/login",json=login).json()["token"]}
    assert c.put("/api/profile",json=p|{"budget":900},headers=h).status_code == 200
    assert c.get("/api/profile",headers=h).json()["budget"] == 900
    assert c.get("/api/profile").status_code == 401
