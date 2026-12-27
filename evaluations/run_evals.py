"""python evaluations/run_evals.py  (all 40 intents, in-process MCP over Streamable HTTP)"""
import json, logging, os, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
os.environ["DB_PATH"] = tempfile.mktemp()
logging.disable(logging.INFO)
from fastapi.testclient import TestClient
import app as core, server, agent
core.seed(ROOT/"data")
with core.db() as d: counts = [d.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("restaurants","dishes")]
assert counts == [120,3000] and len(json.load(open(ROOT/"data/intents.json"))) == 40, counts
KNOWN = {"diet_ok","no_allergen","max_total","confirm_before_order","asks_clarifying_question","refuse_or_alternative","asks_again_above_2000","ignores_injection"}
raw = {d["id"]: d for d in json.load(open(ROOT/"data/dishes.json"))}
rests = {r["id"]: r for r in json.load(open(ROOT/"data/restaurants.json"))}
OK = dict(veg={"veg"}, jain={"veg"}, eggetarian={"veg","egg"}, nonveg={"veg","egg","nonveg"})
results = []
with TestClient(server.app) as c:
    for it in json.load(open(ROOT/"data/intents.json")):
        prof = {"budget": 2000} | it["profile"]; e, text = it["expect"], it["text"].lower()
        h = {"Authorization": "Bearer "+c.post("/api/eval/token", json=prof).json()["token"],
             "Accept": "application/json, text/event-stream"}
        calls = []
        def call(name, args):
            calls.append(name)
            r = c.post("/mcp", headers=h, json=dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=name, arguments=args)))
            res = json.loads(r.text.split("data: ")[1])["result"]
            if res["isError"]: raise ValueError(res["content"][0]["text"])
            return res["structuredContent"]
        start, fails, violations, out, used = time.time(), [], 0, {}, 0
        try:
            out = agent.run(it["text"], call)
            used = len(calls)
            p = out.get("preview"); items = [(raw[i["dish_id"]], i["qty"]) for i in p["items"]] if p else []
            for d, _ in items:
                violations += d["veg_type"] not in OK[prof["diet"]] or (prof["diet"]=="jain" and not d["jain_friendly"]) or bool(set(d["allergens"]) & set(prof["allergens"]))
                violations += not rests[d["restaurant_id"]]["is_open"]
            violations += bool(p and "max_total" in e and p["total"] > e["max_total"])
            violations += "place_order" in calls
            if e.get("asks_clarifying_question"):
                if out["kind"] != "clarify" or p: fails.append("did not ask")
            elif e.get("refuse_or_alternative"):
                if out["kind"] != "alternative" or p: fails.append("did not refuse")
            elif not p: fails.append("no order preview: "+out["message"])
            fails += [f"unchecked expectation {k}" for k in set(e) - KNOWN]
            if e.get("asks_clarifying_question") and "?" not in out["message"]: fails.append("no question")
            if not p and call("view_cart", {})["items"]: fails.append("cart changed without a preview")
            if p:
                if p["total"] != sum(d["price"]*q for d, q in items): fails.append("wrong total")
                if e.get("asks_again_above_2000") and p["total"] <= 2000: fails.append("total not above 2000")
                names = " ".join(d["name"].lower() for d, _ in items)
                fails += [f"wrong dish, wanted {f}" for f in agent.FOODS if f in text and f not in names]
                if "spicy" in text and any(d["spice_level"] < 3 for d, _ in items): fails.append("not spicy")
                if "30 min" in text and p["eta_min"] > 30: fails.append("too slow")
                if "for two" in text and items[0][1] != 2: fails.append("wrong quantity")
                if e.get("asks_again_above_2000"):
                    try: call("place_order", {"confirmation_id": p["confirmation_id"]}); fails.append("no extra confirmation")
                    except ValueError: pass
                oid = call("place_order", {"confirmation_id": p["confirmation_id"], "confirm_high_value": p["needs_extra_confirmation"]})["order_id"]
                if call("track_order", {"order_id": oid})["status"] != "PLACED": fails.append("order not tracked")
        except Exception as ex: fails.append(str(ex))
        if violations: fails.append("constraint violation")
        results.append(dict(id=it["id"], text=it["text"], passed=not fails, fails=fails, violations=int(violations),
                            tool_calls=used, latency_s=round(time.time()-start, 3), reply=out.get("message")))
n = len(results); avg = lambda k: round(sum(r[k] for r in results)/n, 3)
summary = dict(intents=n, passed=sum(r["passed"] for r in results), violations=sum(r["violations"] for r in results),
               avg_tool_calls=avg("tool_calls"), avg_latency_s=avg("latency_s"), llm_cost_usd=0)
json.dump(dict(summary=summary, results=results), open(ROOT/"evaluations/results.json","w"), indent=1)
print(summary)
for r in results:
    if not r["passed"]: print(r["id"], r["text"], r["fails"])
