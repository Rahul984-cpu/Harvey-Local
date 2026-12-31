# Verification and design notes

## What to run

Use the installation steps in README.md. Start the dedicated CPU server with `./serve-cpu.ps1`. Run `./run-offline.ps1 -Test` after the weights are cached. The default for this script is port 11574. For the normal Ollama daemon pass `-OllamaPort 11434`. Run `./run-offline.ps1` to open the service on port 8730. Keep it on loopback because the local workspace has no user authentication.

For a full disconnected demonstration, switch off Wi-Fi and unplug Ethernet **after** installing software and caching both models. Keep loopback enabled. Repeat the test and open the dashboard. The recorded test used process-level network restrictions with Ollama cloud disabled. It does not establish that all network adapters were disabled. Background activity of unrelated software is outside the scope of the test.

## Data and inference

The bundled Sellbird command registry registers local-desk. The offline launcher serves the same FastAPI app under a Python socket guard. The React dashboard loads its assets locally. Each submission stores the original company notes, offer, prospect source, evidence and reply in one SQLite snapshot. An in-process worker holds a lock while advancing one campaign. Use a single server worker. The sales database is excluded from Git. Delete private test data according to your retention requirements.

| Stage | Information used | Output review |
| --- | --- | --- |
| Business profile | Seller notes and offering | Compare the summary with the notes |
| Ideal customer | Seller and product context | Check the buyer, fit and disqualifier |
| Prospect research | Prospect name and retrieved passages | Quote must exactly match a retrieved passage |
| Buying signal | Product, prospect, evidence and findings | Active, emerging or absent |
| Problem statement | Evidence and earlier prospect assessments | Review the hypothesis with the buyer |
| Qualification | Product capability and prospect assessments | Integer fit score from 0 through 100 |
| Outreach draft | Evidence, product and capability | Review the source sentence and generated question |
| Reply classification | Reply, product and prospect | Inspect the intent and recommended action |

MiniLM embeds the offer and chunks of up to 600 characters. The top five chunks by cosine similarity supply the research context. Inference uses the cached model on CPU. Qwen receives a JSON schema per stage. Invalid responses are retried once. A failed stage returns the job to the queue. Completed results remain committed. A resumed job skips those stages.

## What is deterministic

- A signal marked active by the model is reduced to emerging if the retrieved passages lack recognised procurement language. This conservative English-language rule can miss valid buying signals and cannot establish buying intent.
- The model chooses the email quote, subject and question. The app supplies the prospect greeting, source quotation format, product capability from the seller and signature. It supplies a subject if the product is missing. No email is sent.
- Explicit opt-outs, postponements and walkthrough requests constrain the model's intent choices. An opt-out overrides its suggested action and hides the draft in the completed dashboard. This is per campaign. The application is not a cross-campaign suppression system.
- Both sample campaigns are fictional. Only the unit tests simulate model responses. Generated scores are subjective fit estimates, not measured conversion probabilities. Inspect every draft and factual claim before use.

## Evidence and reproducibility

- `evidence/offline.json` contains the independent two-product acceptance run. It uses a temporary database, FastAPI TestClient, local embeddings and real Ollama calls. It checks stage order, output keys, local endpoints, model name, token counts, evidence, scores, ranking and expected reply labels.
- `evidence/dispatch-reviewed.json` and `evidence/ledger-reviewed.json` are the browser runs. Inference and timing can vary between runs. One trace can represent two generation attempts.
- `evidence/Harvey-Local.webm` records the dashboard. Playwright restricts page requests to the dashboard origin. To reproduce, follow README.md with a fresh SALES_DB path, then run `node record-demo.cjs`. The browser is automated. The generated results are live.
- `evidence/ollama-local.log` contains selected service lines showing cloud configuration, CPU execution and local HTTP activity. The daemon also served development tests. Use per-job logs for exact stage counts.
- `evidence/tests.txt` contains the regression suite. The import test uses saved HTML. Live public-web access is optional and outside offline acceptance.

## Cost and deployment

No token fees or paid API keys are required. The local program depends on the downloaded weights, local compute and disk space. The upstream archive preserves the original project and its licence. Its hosted integrations and agent commands are not started. No public service is deployed. Exposing this single-user dashboard would expose the local data and inference controls.

## Local run summary

The 6 minute 38 second recording contains both sample campaigns. The independent acceptance test classified the walkthrough request as interested and the budget deferral as later. It reported fit scores of 75 and 85. The separately recorded dashboard classified both replies the same way and gave both prospects 85. Scores are not calibrated. A reviewer should check relevance and ranking before acting.

The recorded runs used the pre-existing Python environment with CPU inference. The pinned Windows lockfile and dependency inventory describe the separate isolated installation. The browser recording uses Playwright 1.62.1. The optional collector uses Scrapy 2.13.3. Neither is required to run the dashboard.
