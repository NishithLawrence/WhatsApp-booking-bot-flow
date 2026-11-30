# Skyppy AI & Automation internship assessment

This repository contains a local Bengaluru ride-booking simulation, an executed ETA prediction notebook and a short write-up on address accuracy and post-launch monitoring.

## Run the ride demo

Use Python 3.13 and Ollama with the local `qwen2.5:3b` model. In the supplied workspace, the virtual environment and model are already installed. If setting up a fresh checkout, create the environment with `py -3.13 -m venv .venv`, install packages with `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, and download the model with `ollama pull qwen2.5:3b`. Start Ollama if it is stopped.

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn booking.main:app --host 127.0.0.1 --port 8765
```

Open [the ride demo](http://localhost:8765). The API uses `http://localhost:11434` by default. Set `OLLAMA_URL` if your local installation uses a different address.

1. Send **Need a cab from Whitefield to MG Road at 6 pm.** The bot shows a demonstration quote of 18 km and ₹384. Select **Confirm simulation** to finish.
2. Reset and send **I need a cab from Whitefield at 7 pm.** Reply **MG Road** when asked where you are going. The review retains Whitefield, 7 pm and cab.
3. Before confirming, try **Change pickup to Indiranagar**. The supported quote changes to 5 km and ₹150. An endpoint such as the airport gives an unsupported-route response.

## Architecture

The HTML, CSS and JavaScript interface calls `POST /api/chat`. FastAPI sends the current message and any pending field to Ollama's chat endpoint with a JSON schema. Pydantic validates the response and normalizes taxi to cab. The server merges populated fields into an in-memory session, asks for missing details and looks up the endpoint pair in a small local route table. The fare is the service base fare plus the demonstration distance multiplied by the per-kilometre rate. Confirmation changes session state only after a supported route has been reviewed.

The route table pairs MG Road with Whitefield (18 km), Indiranagar (5 km) or Koramangala (7 km). Distances and fares are demonstration estimates. The prototype stores time as entered, uses local in-memory sessions that clear on restart and does not connect to WhatsApp, maps or ride dispatch.

## ETA prediction

The [executed notebook](notebooks/eta_prediction.ipynb) regenerates [2,000 synthetic trips](data/trips.csv) with seed 42, uses an 80/20 split and fits preprocessing on training rows only.

| Model | Test MAE (minutes) |
| --- | ---: |
| Linear Regression | 4.8172 |
| Random Forest | 2.5656 |

On the held-out set, shuffling distance increased the forest's MAE by 21.838 minutes and shuffling traffic increased it by 9.914. The generator explicitly combines distance and traffic through a traffic-dependent pace. The notebook includes exploration, metric and importance charts, and discussion of what the synthetic results can support.

Rerun the notebook from the repository root:

```powershell
.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks/eta_prediction.ipynb
```

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
# With the app and Ollama already running
.\.venv\Scripts\python.exe tests/live_ollama.py
```

## Submission materials

- [One-page write-up](docs/writeup.md)
- [Two-minute demo script](docs/demo_script.md)
- [20-minute review notes](docs/review_notes.md)

ChatGPT assisted with assignment analysis, architecture and prompting. Codex assisted with implementation, testing and documentation.
