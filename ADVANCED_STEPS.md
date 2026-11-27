# Advanced Steps (13-17)

## 13) Usability Evaluation (SUS)

1. Recruit at least 3 participants.
2. Ask each participant to complete tasks:
   - UC1: ask KB question and open source note.
   - UC2: run team for one recipe request.
   - UC4: save approved result with reviewer confirmation.
3. Record time and errors in `eval/usability_runs.csv`.
4. Record SUS answers in `eval/sus_answers.csv`.
5. Calculate SUS score with `eval/sus.py`.

## 14) Playwright E2E

Run:

```bash
npx playwright install
npx playwright test
```

Config: `playwright.config.ts`
Spec: `tests/e2e/demo.spec.ts`

## 15) Docker

Rootless Docker image is provided in `Dockerfile`.

Build and run:

```bash
docker build -t lab04-workbench .
docker run --rm -p 8501:8501 \
  -e GEMINI_MODEL=gemini-3.8-flash \
  -e OBSIDIAN_VAULT=/data/vault \
  -e CHROMA_PATH=/data/chroma \
  -e WORKBENCH_DB=/data/workbench.db \
  -v /host/vault:/data/vault \
  -v /host/chroma:/data/chroma \
  lab04-workbench
```

## 16) Demo Publishing

### Streamlit Community Cloud

- Set app file: `tests/demo_app.py`.
- Add required secrets in cloud settings if needed.
- Do not upload `.env` and real vault/index.

### Hugging Face Spaces

- Use Streamlit SDK.
- Entrypoint: `tests/demo_app.py`.
- Keep only demo mode without real API keys.

## 17) Gradio comparison

Alternative implementation is in `gradio_app.py` using the same service layer.

Run:

```bash
python gradio_app.py
```

Compare against Streamlit by startup time, clarity of workflow state, and export ergonomics.
