# Deploy MiniC Studio on Render

## 1. Prepare your GitHub repository

1. Extract the ZIP. Open the `MiniCompiler` folder, not the outer ZIP folder.
2. Create a new **private** GitHub repository at https://github.com/new, e.g. `minic-studio`. An empty repository is simplest.
3. In VS Code open a terminal in MiniCompiler. Run (install Git first if necessary):

```sh
git init
git add .
git commit -m "MiniC Studio Render deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/minic-studio.git
git push -u origin main
```

Replace YOUR_USERNAME with your GitHub username. Authenticate using GitHub's supported sign-in flow. If using GitHub's web upload, upload the *contents* of MiniCompiler, including the `web/` and `examples/` directories, not the ZIP itself. Git is preferable because it includes hidden configuration folders. Do not commit `.venv`, secrets or caches. The private repository can still back a public Render website. If the report contains private student details, keep those files offline instead of pushing them.

## 2. Deploy (recommended: Blueprint)

1. Go to https://dashboard.render.com/ and sign in.
2. Choose **New > Blueprint**, connect GitHub, and select your repository. Grant repository access if prompted.
3. Render reads `render.yaml` from the root. Review the service (`minic-studio`, Python, Free, Singapore) and confirm that no paid resources are selected. Choose a unique service name if required.
4. Deploy. Check the build and deploy logs. Render assigns the public HTTPS URL when ready.

## Alternative: manual Web Service

Choose **New > Web Service**, select your GitHub repository, and enter:

| Field | Value |
|---|---|
| Name | minic-studio (or another available name) |
| Runtime | Python 3 |
| Branch | main |
| Region | Singapore, or your preferred available region |
| Root Directory | blank if compiler.py is at repository root; MiniCompiler if you uploaded that enclosing folder |
| Build Command | `pip install -r requirements.txt && python -m unittest -v` |
| Start Command | `python web_app.py --host 0.0.0.0 --no-browser` |
| Instance Type | Free |
| Health Check Path | `/healthz` (Advanced settings) |

Render supplies `PORT` automatically (usually 10000). Do not hardcode port 8000 in the cloud start command. No database, secrets, Node.js or manually uploaded virtual environment is required. The server defaults to localhost when run locally.

## 3. Verify your live website

- Open the actual HTTPS URL from your Render dashboard. Do not use localhost or a guessed URL.
- Open `/healthz` on that domain. Expected JSON: `{"status": "ok"}`.
- Load the demo and click Compile & Run: output 30, main return value 0.
- Inspect Tokens, AST, Symbols, TAC, Assembly and Machine code.
- Load recursion: output 120. Load error: semantic error for undeclared variable.
- Free services may sleep after inactivity and take time to wake. Open the website before the viva; keep `run.bat` as an offline backup. Free plan availability and limits can change.

## Troubleshooting

| Symptom | What to check |
|---|---|
| No open ports detected | Start command includes `--host 0.0.0.0`; app uses `PORT` |
| Cannot open web_app.py | Root Directory must point to the folder containing web_app.py |
| Build failed | Check tests and logs; ensure all files and examples were uploaded |
| Private repo not listed | Grant Render access in GitHub app settings |
| Blank page or missing assets | Upload complete web/ directory |
| Compiler busy | Two concurrent workers are allowed; retry after a few seconds |
| First page slow | Free instance may be waking up |

## Optional Docker deployment

The native Python approach above is recommended. Alternatively choose Docker runtime in a manual Render Web Service; the root Dockerfile runs as an unprivileged user and reads PORT. Do not set a native Python start command for Docker. Local Docker example: `docker build -t minic-studio .` then `docker run --rm -p 8000:10000 minic-studio` and open http://localhost:8000. The Docker image has not been built in the preparation environment.

## Scope and safety

This is an educational compiler, not a production multi-tenant execution service. It executes only MiniC virtual instructions, not arbitrary Python or shell code. Source, request size, instruction count, integer size, worker duration and concurrent compiler jobs are limited. The HTTP server also has a socket idle timeout. These are partial safeguards, not full sandboxing, authentication, per-user rate limiting or DDoS protection. Use the public deployment for a short supervised demonstration. No deployment account has been connected and no public URL has been created yet.

## Official references

- https://render.com/docs/web-services
- https://render.com/docs/blueprint-spec
- https://render.com/docs/free
- https://render.com/docs/health-checks
