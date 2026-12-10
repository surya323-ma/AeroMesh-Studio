# Deploy to GitHub + Render
```bash
git init && git add . && git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<you>/aeromesh-studio.git
git push -u origin main
```
1. Render dashboard → **New → Blueprint** → select the repo (`render.yaml` is picked up).
2. Set `UPLOAD_TOKEN` in Environment so only people with the token can start jobs.
3. Use the **Standard** plan (2 GB RAM). Dense stereo holds a 96-plane cost volume in memory; 512 MB plans get OOM-killed.
4. The 10 GB disk at `/data` keeps results across deploys (disks need a paid plan).
Health check: `/healthz`.
