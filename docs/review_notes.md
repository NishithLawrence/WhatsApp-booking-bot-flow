# 20-minute review notes

## Minutes 0–6 · Bot workflow

- The browser sends a message and session ID to FastAPI. The server assigns a UUID, stores details in memory, and serializes updates within a session.
- The extraction request gives Qwen the current message and the field the bot is waiting for. Ollama generates structured JSON and Pydantic validates it. The extractor checks that a predicted service has a matching word in the current message because Qwen assigned a cab on a destination-only reply during live testing. Null fields leave existing values intact. Explicit corrections replace populated fields.
- Review the route lookup and pricing in `booking/main.py`. Endpoint keys are case-insensitive and routes are bidirectional. Cab pricing is ₹60 + ₹18/km and auto pricing is ₹35 + ₹13/km.
- Confirmation is a server-side transition allowed only after a supported quote. Corrections generate a fresh review. Reset clears the state. Time is held as customer text.

## Minutes 6–13 · ETA notebook

- Seed 42 generates 2,000 trips. Duration combines a fixed delay, distance multiplied by traffic-dependent minutes per kilometre, rush-hour delay and noise.
- A fixed 80/20 split gives 1,600 train and 400 test rows. The target stays out of the predictors. One-hot preprocessing is fitted inside each training pipeline.
- MAE is the average absolute prediction error in minutes. Explain why the forest can learn interactions that the additive linear baseline misses.
- Permutation importance shuffles one original held-out feature at a time and measures the average increase in MAE over 12 repeats. Error bars show repeat standard deviation.

## Minutes 13–20 · Verification and production tradeoffs

- Run the mocked pytest suite separately from the live Ollama script. Show the difference between a test of session logic and a test of real extraction.
- The application uses a finite demo route table and in-memory sessions for a single local process. For production, discuss geocoding, address ambiguity, quote versioning and idempotent dispatch.
- Review the metrics in the write-up. The synthetic performance should be validated on chronological real-trip data before use, especially if actual traffic at trip time would be unavailable when quoting.
- ChatGPT assisted with assignment analysis, architecture and prompting. Codex assisted with implementation, testing and documentation.
