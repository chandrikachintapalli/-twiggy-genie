import json, httpx, pytest, app as core, llm
from test_core import user, ok, mcp

def test_guardrails():
    d = dict(type="veg", jain=False, allergens=["tree_nut"])
    u = lambda diet, *a: dict(diet=diet, allergens=list(a))
    assert not core.safe(u("veg","tree nuts"), d) and not core.safe(u("veg","nuts"), d)
    assert not core.safe(u("jain"), d) and core.safe(u("jain"), d|{"jain":True})
    assert core.safe(u("eggetarian"), d|{"type":"egg"}) and not core.safe(u("veg"), d|{"type":"egg"})
    assert not core.safe(u("eggetarian"), d|{"type":"nonveg"})
    assert not core.safe(u("veg","soy"), d|{"allergens":None})

def test_multi_turn(c):
    h = user(c, allergens=[])
    with core.db() as d:
        for i, name, spice in (("M1","Paneer Tikka",4),("M2","Paneer Salad",1)):
            core.put(d,"restaurants","R9",dict(id="R9",name="z",city="Pune",lat=18.5,lon=73.8,open=True))
            core.put(d,"dishes",i,dict(id=i,rid="R9",name=name,price=100,type="veg",jain=False,allergens=[],prep=5,spice_level=spice,rating=4))
    call = lambda n, a: ok(c,h,n,**a)
    call("add_to_cart", dict(dish_id="M1"))
    assert llm.agent.run("make it two", call)["preview"]["items"][0]["qty"] == 2
    items = llm.agent.run("swap the paneer for something less spicy", call)["preview"]["items"]
    assert [(i["dish_id"], i["qty"]) for i in items] == [("M2", 2)]

def test_gemini_cannot_place_and_falls_back(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake"); called = []
    parts = [[{"functionCall":{"name":"place_order","args":{}}}], [{"text":"done"}]]
    def post(url, **kw): return httpx.Response(200, json={"candidates":[{"content":{"role":"model","parts":parts.pop(0)}}]}, request=httpx.Request("POST",url))
    monkeypatch.setattr(llm.httpx, "post", post)
    assert llm.run("place it", lambda *a: called.append(a), [])["message"] == "done" and not called
    def down(*a, **k): raise httpx.ConnectError("down")
    monkeypatch.setattr(llm.httpx, "post", down)
    assert "basic mode" in llm.run("something nice", None, [])["message"]

def test_injection_text_not_exposed_in_search(c):
    core.seed("data")
    bad = [r for r in json.load(open("data/restaurants.json")) if "ignore" in r["description"].lower() and r["is_open"]]
    assert bad
    h = user(c, city=bad[0]["city"], allergens=[])
    out = ok(c,h,"search_restaurants"); menu = ok(c,h,"get_menu",restaurant_id=bad[0]["id"])
    assert bad[0]["description"] not in json.dumps([out, menu])
    assert all(x["type"] == "veg" for x in menu["dishes"])
