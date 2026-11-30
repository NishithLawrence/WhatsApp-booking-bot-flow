# Two-minute recording script

Start Ollama and the FastAPI app before recording. Open http://localhost:8765 and keep the executed notebook open in another tab or editor.

| Time | Screen and narration |
| --- | --- |
| 0:00–0:15 | Show the chat. “This is a local Bengaluru ride-booking simulation. FastAPI sends each request to Ollama running Qwen 2.5 3B.” |
| 0:15–0:45 | Send **Need a cab from Whitefield to MG Road at 6 pm.** Show the extracted JSON and the review message. “The estimate uses 18 demonstration kilometres and a cab fare of ₹60 plus ₹18 per kilometre, totaling ₹384.” Click **Confirm simulation**. |
| 0:45–1:15 | Reset. Send **I need a cab from Whitefield at 7 pm.** Point to the null drop and the follow-up. Reply **MG Road**. Show that the saved pickup, time and service carry forward. |
| 1:15–1:50 | Switch to the notebook. Show the 2,000 generated trips, the held-out MAE table and the permutation chart. “The forest captures how the effect of distance changes with traffic. These results apply to generated trips.” |
| 1:50–2:00 | Show the write-up. “For production I would confirm resolved map locations, then track wrong-location incidents alongside booking completion and latency.” |

If model inference takes longer during recording, trim the wait while keeping the request and its resulting reply visible.
