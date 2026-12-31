# Harvey Local Sales Desk

[Watch or download the 6-minute 38-second demo](https://raw.githubusercontent.com/Rahul984-cpu/Harvey-Local/main/evidence/Harvey-Local.webm) · [Acceptance results](evidence/offline.json) · [Technical notes](VERIFICATION.md)

The GitHub video is a 2 fps copy of the complete browser recording. To recover the original at full frame rate, run `python evidence/restore_video.py` after cloning. It joins the nine binary parts and verifies the original SHA-256 checksum. The demo shows application-level network isolation. A separate [Windows offline test](evidence/physical-offline.json) passed on 31 December 2026. Both products completed all eight stages. Across 106 samples over 112 seconds, Wi-Fi was down and no other monitored IP connection was active. The monitor excludes loopback and the WSL virtual switch.

A single-user React and FastAPI workspace for qualifying prospects against different products. Campaigns, source text, model outputs, fit scores and inference traces stay in SQLite. Two fictional campaigns demonstrate different products and buyer signals.

## Install on Windows

Use Python 3.11, Ollama and about 8 GB of available disk for a CPU-oriented installation. The compiled React dashboard ships with this folder. PowerShell from the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python download_embedding.py
ollama pull qwen2.5:1.5b
.\.venv\Scripts\python dependency_inventory.py
```

For the exact Windows Python 3.11 package versions used in the clean installation, replace requirements.txt with requirements-windows.lock in the install command.

### Recommended CPU setup

After the downloads above, open two PowerShell terminals in this directory. In the first, run `./serve-cpu.ps1`. In the second, run `./run-offline.ps1` and open http://127.0.0.1:8730. The separate CPU daemon on port 11574 leaves the usual Ollama server untouched. To validate both products, run `./run-offline.ps1 -Test` in a third terminal. Close unused applications on memory-constrained systems. Run the acceptance test separately from a live demo for best performance.

### GPU or default Ollama setup

Run Ollama locally with cloud features disabled. If the tray application already owns the default port, quit it before starting this server, or select an unused loopback port in both processes.

```powershell
$env:OLLAMA_NO_CLOUD='1'
$env:OLLAMA_HOST='127.0.0.1:11434'
ollama serve
```

In another terminal run ` .\start.ps1 ` or ` .\.venv\Scripts\python -m uvicorn app:app --host 127.0.0.1 --port 8730 `. Open **http://127.0.0.1:8730**. Use a single Uvicorn worker. On Linux use `.venv/bin/python` and export the same environment variables.

## Workflow

Select a sample or enter the seller, product, prospect, source, evidence and reply. Start the run. The desk builds a business profile and ICP, retrieves relevant passages from the prospect text with local embeddings, researches the prospect, classifies buying signals, proposes a pain hypothesis, scores fit, drafts an email and classifies the reply. Open the evidence and inference log to inspect the inputs, exact quote, model, loopback endpoint, generation time and token count. Tokens are a diagnostic counter. Monetary inference fees are zero.

Run the second sample and filter the pipeline by product. Higher scores appear first. Scores are model assessments of fit. The outreach is a draft for human review. Any historical configuration can be loaded with **Reuse these inputs**.

## Research

For saved pages: `python import_page.py saved.html prospect.txt`. Import the text in the dashboard. For a permitted public page, optionally install `Scrapy==2.13.3` and run `python collect_page.py https://example.org/article prospect.txt`. The separate collector respects robots.txt and fetches a single page. It requires internet connectivity. For a browser layout check, run npm install --no-save playwright@1.62.1 and npx playwright install chromium once, then node visible-text.cjs saved.html prospect.txt. This reads visible text offline with JavaScript execution disabled. Save rendered content first for dynamic sites. Public collection is independent of inference.

## Architecture and recovery

The browser talks only to the local backend. SQLite stores an immutable snapshot per run. A worker serialises campaigns and commits each completed stage and its log together. A failed request leaves the job queued with a visible error. On restart, interrupted work returns to the queue. Restore Ollama or the missing embedding model, then click **Resume run**. Completed stages are reused. A crash between generation and its database commit can repeat that one stage. No email is sent.

The model client uses Python HTTPConnection with a fixed IPv4 loopback host and an allowlist of local model tags. It does not follow redirects or use proxy environment settings. The embedding loader requires a pinned cached snapshot and offline mode. An installation-time model download is explicit. No provider credentials, paid enrichment, telemetry integration or hosted inference endpoint is configured.

**Model sizes.** Default Qwen2.5 1.5B fits a typical 16 GB laptop including an RTX 2050. CPU-only execution is supported. The runtime reports physical and available RAM, logical CPUs and NVIDIA VRAM when visible. For at least 32 GB system RAM or 8 GB NVIDIA VRAM the recommendation is Qwen3 8B; available memory and competing workloads affect performance. To try it, install it with `ollama pull qwen3:8b`, set `$env:SALES_MODEL='qwen3:8b'` and restart FastAPI. The app never pulls a missing generation model automatically.

## Offline acceptance and demo

1. Complete installation and model downloads. Start Ollama with cloud disabled. Disconnect external networking while keeping loopback available.
2. From the active venv run `python acceptance.py`. It exercises the API with a fresh temporary database and the real inference client. The test additionally rejects Python socket connections to external addresses. That guard covers the application process; physical disconnection also covers the Ollama daemon. Each of two campaigns must complete eight ordered stages with eight loopback traces, token counts, expected reply intent, matching evidence, valid signal and score. The test also verifies descending score order. Inspect `evidence/offline.json` for the raw outputs and status.
3. With the app running, show the offline network status on screen, run both sample products, compare their scores and inspect the reply and evidence. Demonstrate recovery by stopping Ollama, starting another run, restoring Ollama and clicking Resume.
4. Optional browser recording: install `npm install --no-save playwright@1.62.1` and `npx playwright install chromium` while connected. With offline_server.py running and external networking disconnected for a physical-isolation demonstration, execute `node record-demo.cjs`. It records a real browser run and saves a completion screenshot and `evidence/Harvey-Local.webm` after all stages succeed. The browser capture alone cannot show the OS network status.
5. `python -m unittest -v test_desk` runs deterministic tests for resume, validation, dashboard assets and HTML import. The resume test uses an explicitly simulated model. It is separate from acceptance.

## Harvey integration and verification

The main branch descends from the full Sellbird history at b9787e43dd06f75fb000b42aab8cd611fd93abb4. The upstream tree is preserved in upstream-source/. The local launcher registers the sales desk with the original Sellbird command registry and invokes its registered handler. The subscription-based heartbeat is outside the local execution path. Both launchers run the same FastAPI application.

The packaged video and test procedure are described in [VERIFICATION.md](VERIFICATION.md).

Run the standalone command with python local_desk.py --port 8730. For a demo with application-level network isolation, start python offline_server.py instead. This limits outbound connections from the application to loopback. The browser recorder also restricts page traffic to the local dashboard. The host network interface may remain enabled for other applications.

The evidence directory contains the machine-readable acceptance report, runtime logs, unit test results and model outputs. Assess generated scores as decision support. Small models can overstate buyer intent. The model classifies replies with constraints for explicit contact preferences and direct walkthrough requests. See VERIFICATION.md for the policy rules and their limits.

Upstream extension API: https://github.com/ethanplusai/sellbird/blob/main/docs/extensions.md

## Licences and cost

| Component | Declared licence |
|---|---|
| Upstream Sellbird | AGPL-3.0, per upstream LICENSE |
| Ollama; React, React DOM, Scheduler; esbuild; FastAPI; Pydantic; Beautiful Soup | MIT |
| Qwen2.5 0.5B/1.5B Instruct and Qwen3 4B/8B | Apache-2.0 for these specific model families and sizes |
| all-MiniLM-L6-v2; Sentence Transformers; Transformers; Hugging Face Hub; optional Playwright | Apache-2.0 |
| PyTorch; Uvicorn; psutil; HTTPX; optional Scrapy | BSD-3-Clause |
| Python; SQLite | PSF-2.0; public domain, respectively |

React distribution notices are included in static/. Run dependency_inventory.py in the clean installation to inventory transitive distribution versions and licence notices. NVIDIA drivers and associated CUDA runtime components have separate vendor terms; CPU mode avoids a GPU requirement. Local storage, electricity and hardware are the operator's costs. No subscriptions or API keys are needed. To rebuild the dashboard, install Node, run npm ci, then npm run build.

Model references are available on Hugging Face for [Qwen2.5](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct), [Qwen3](https://huggingface.co/Qwen/Qwen3-8B) and [MiniLM](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2).

## Physical disconnection test on Windows

Start `./serve-cpu.ps1` in one terminal and leave it open. In another terminal run `./physical-test.ps1`. Turn off Wi-Fi and unplug Ethernet when prompted. Leave them off until PASS or FAIL appears. The script waits for a detected Wi-Fi interface to go down, checks active IP interfaces every second during both local campaigns and writes `evidence/physical-offline.json`. A sampled reconnection fails the run. Loopback and the WSL virtual switch are excluded. The check assumes a Windows laptop with a Wi-Fi adapter and cannot certify the absence of unusual virtual routes. The bundled browser video shows application isolation only.
