## Autonomous Product Factory (scheduled)

The **Autonomous Product Factory** is a separate GitHub Actions workflow. It is designed to run without a founder writing a product brief for each cycle:

1. Researches a small set of public web signals.
2. Chooses one narrow product opportunity and records assumptions.
3. Generates a complete static browser MVP (HTML, CSS and JavaScript).
4. Runs static contract checks, JavaScript syntax validation and an HTTP smoke test on a separate GitHub-hosted runner job.
5. If validation passes, pushes a versioned product branch and opens a GitHub PR automatically.
6. Deploys the validated static site to GitHub Pages.

The workflow runs weekly and can be started with **Actions → Autonomous Product Factory → Run workflow**. Each run is bounded to one product. It does not send customer messages, collect payments, create accounts with third-party providers or use paid services.

### One-time setup required

This cannot call the Ollama instance inside a temporary Colab runtime: GitHub-hosted runners cannot reach Colab's localhost. Configure a stable, reachable HTTPS Ollama-compatible endpoint:

- Add repository Actions secret `OLLAMA_BASE_URL` with the HTTPS base URL (the factory appends `/api/chat`).
- Optionally add `OLLAMA_API_KEY` if the endpoint requires bearer authentication.
- Optionally add repository Actions variable `OLLAMA_MODEL`; default is `qwen2.5:3b`.
- Do not expose an unauthenticated Ollama server to the public internet. Use a private authenticated gateway or hosted endpoint.

Enable GitHub Pages once in **Settings → Pages → Build and deployment → Source → GitHub Actions**. The workflow needs the repository's normal Actions permissions for pushing a branch, opening a PR and deploying Pages.

### Autonomy and boundaries

After this one-time setup, scheduled product selection, generation, validation, PR creation and Pages deployment run automatically. The generated product is a static browser application; its data can only persist in the user's browser unless a future version adds a backend. The workflow does not automatically merge the generated PR into `main`; the live Pages deployment comes from the validated artifact. A green smoke test is not proof of security, product-market fit or real customer demand. The product report records research snippets as leads and assumptions, not validation.

The workflow does not currently read production user feedback, monitor conversion, or automatically revise an existing product based on real customer usage. It creates one new MVP per scheduled run and keeps a PR/report trail for each run.
