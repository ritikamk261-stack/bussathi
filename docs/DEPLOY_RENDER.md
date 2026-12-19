# Deploy BusSathi permanently with Render

1. Push this repository to GitHub.
2. Open https://dashboard.render.com and create a Blueprint.
3. Select the GitHub repository and approve `render.yaml`.
4. Render will create:
   - `bussathi-api` as a Docker web service
   - `bussathi-web` as a static site
5. Wait for both deployments to finish.
6. Open `https://bussathi-web.onrender.com`.

The temporary Cloudflare tunnel is only needed for local demos. It is not required after deployment.

Important: The free hosting setup uses local SQLite data that can reset during service restarts. Use Render persistent storage or an external database for durable data.
