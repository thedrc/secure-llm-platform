# Secure LLM Platform

A platform for running LLM applications safely in production, built in small steps.

## Status

- [x] Step 1: API that calls an LLM, with tests
- [x] Step 2: Docker image and CI pipeline
- [ ] Step 3: Model gateway on Kubernetes, deployed with Terraform
- [ ] Step 4: Tracing and automated evaluation
- [ ] Step 5: RAG service
- [ ] Step 6: Threat model and attack tests

Not production-ready yet: the API has no authentication or rate limiting. Run it locally only.

## Run it (Windows PowerShell)

Needs Python 3.10+ and [Ollama](https://ollama.com).

```powershell
ollama pull llama3.2
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.venv\Scripts\python -m pytest
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://localhost:8000/docs and try `POST /chat`.

To use another OpenAI-compatible provider, change the values in `.env`.


NB: Lock dependencies with hashes
The locked versions don't update themselves, so they miss security fixes until you regenerate the files. 
pip-audit warns you when a locked version becomes vulnerable. To update, run the two uv commands again with --upgrade and open a pull request.
