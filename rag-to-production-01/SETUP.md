# Setup: do this BEFORE the session (10 minutes)

You need:
- **Python 3.10+**
- an **IDE**
- an **OpenAI API key**: the labs use `gpt-5-mini`
- for Lab 6's container part only: **Docker Desktop** (optional)

## 1. Get the code
```bash
# clone or unzip it, then:
cd rag-to-production-01
```

## 2. Create a virtual environment
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
```
The venv is active only in the terminal where you ran `activate`: the prompt then starts with `(.venv)`. Being inside
the `.venv` folder does not activate it. **In every new terminal**, `cd` to this folder (`rag-to-production-01`, not
`.venv`) and run `source .venv/bin/activate` again before `python`, `pytest` or `fastaiagent`.

## 3. Install the SDK
```bash
pip install -r requirements.txt    # fastaiagent[kb,ui,otel-export,postgres,mcp]==1.110.0 + pytest
fastaiagent version                # must say: fastaiagent 1.110.0
which fastaiagent pytest           # both must be inside this folder's .venv/bin   (Windows: where fastaiagent)
```
If a check points somewhere else, another Python on your machine is ahead of the venv on your `PATH`, and its older
`fastaiagent` or `pytest` will answer instead. This can happen **even with `(.venv)` in the prompt**: in an editor's
terminal that activates the venv for you, or in a new shell opened inside an activated one. Type
`source .venv/bin/activate` in that terminal and check again.

## 4. Set your API key
```bash
export OPENAI_API_KEY=sk-...       # Windows PowerShell: $env:OPENAI_API_KEY="sk-..."
```
Put it in your shell profile (`~/.zshrc` or `~/.bashrc`) so new terminals have it.

**The key never goes in code.** `LLMClient(provider="openai", ...)` reads `OPENAI_API_KEY` from
the environment, and each provider reads its own variable. Without it, the first run fails with
`LLMProviderError: No API key for provider 'openai'`.

Optional, for Lab 2a only: `ANTHROPIC_API_KEY` and/or `GEMINI_API_KEY`.

## 5. Smoke test (about 1 minute; run it before class)
From the repo root:
```bash
python labs/lab1_build_agent/solution.py
```
The first run also downloads a small local embedding model (~70 MB) and builds the knowledge-base index.
You should see three answers:
- **30 days**
- **$24.00** (with `'defective': True`)
- **not_eligible**

Each comes with a latency, a cost and a `trace` id. If you see them, **you're ready.**

Optionally, check the Local UI: open a second terminal, `cd` to this folder, `source .venv/bin/activate`, then
`fastaiagent ui --no-auth`. Open http://127.0.0.1:7842 and find the three traces.

### Lab 6 only (optional): Docker
```bash
docker --version && docker compose version
docker pull postgres:16-alpine && docker pull jaegertracing/all-in-one:1.62.0
export OPENAI_API_KEY=...   # if it isn't already set in this terminal (the compose file refuses to start without it)
(cd labs/lab6_deploy && docker compose build)   # ~1.5 min once; in class it then starts in seconds
```
Do this **before** the session: on conference Wi-Fi the first build can take 10 minutes. No Docker? Skip Ex 6.4 and
watch the facilitator's demo. Everything else in Lab 6 runs without it.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `LLMProviderError` / 401 | `OPENAI_API_KEY` isn't set in *this* terminal, or the key has no credit. |
| `command not found: python` | Use `python3` (and `python3 -m venv`). |
| `fastaiagent: command not found` | The venv isn't active: `source .venv/bin/activate`. |
| `ModuleNotFoundError: fastaiagent` | Run `pip install -r requirements.txt` inside the active venv. |
| `fastaiagent ui` prints `Missing packages: itsdangerous` (or another package), or `fastaiagent version` isn't `1.110.0` | Another `fastaiagent` on your machine is ahead of the venv's. Type `source .venv/bin/activate` in *this* terminal, even if the prompt already shows `(.venv)`, then check that `which fastaiagent` ends in `.venv/bin/fastaiagent`. Or call it by its path: `.venv/bin/fastaiagent ui --no-auth`. |
| `[tip] Run labs from the repo root…` | `cd` to `rag-to-production-01/` and run `python labs/...`. Traces and evals then share one Local UI project. |
| Answers ignore a change you made to `data/kb/*.md` | Re-index: `fastaiagent kb clear --name nimbus_help`, then run again. |
| The embedding-model download fails (proxy) | Set `HTTPS_PROXY`, or run the smoke test once on an open network: the model is cached. |
| Local UI port 7842 busy | `fastaiagent ui --no-auth --port 7900` |
| Lab 6: port 8000 / 8001 / 8080 already in use | `--port 8010` (uvicorn, `agent serve`), or change `ports:` in `docker-compose.yml` |
| A turn takes > 15 s | Normal for the first call (model warm-up). If it persists, check `NIMBUS_REASONING` isn't set to `high`. |

## Cost
Each student spends **well under $1** for the whole session on `gpt-5-mini`.
