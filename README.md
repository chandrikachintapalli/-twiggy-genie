# Twiggy Genie (core)
    pip install -r requirements.txt
    python app.py path/to/dataset_folder      # seed; expect 120 and 3000
    uvicorn app:app --port 8000
    curl -X POST localhost:8000/api/eval/token -H 'content-type: application/json' \
      -d '{"diet":"veg","allergens":["peanuts"],"city":"Hyderabad","budget":500}'
MCP Inspector (`npx @modelcontextprotocol/inspector`): Streamable HTTP, `http://localhost:8000/mcp`,
header `Authorization: Bearer <token>`.

## Full app
    pip install -r requirements.txt
    python app.py data                 # folder holding restaurants.json and dishes.json
    uvicorn server:app --port 8000     # REST (/docs) and /mcp; use this instead of app:app
    streamlit run genie.py
    pytest

## Deploy (not yet done or verified)
Put the dataset in `data/`, push to GitHub, then in Render choose New > Blueprint and pick the repo.
Set `API_URL` on twiggy-genie to the twiggy-api URL. The API service uses a paid plan for its disk.

## Evaluation
    python evaluations/run_evals.py   # results in evaluations/results.json

## Gemini and delivery location
Set `GEMINI_API_KEY` in the environment of `streamlit run genie.py` (`.env` is not loaded automatically). Without it the rule-based agent is used.
Profiles accept optional `lat`, `lng`, `address`; ETA uses coordinates, else the city centroid.

## Verification status
pytest passes; evaluation: 34/40 with the rule-based agent. Gemini was tested only against mocked responses. Docker and Render are unverified.
