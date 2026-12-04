# Publish Smart Farm AI on GitHub and Render

This project is prepared for a **public demonstration deployment** on Render.

## 1. Create the GitHub repository

1. Sign in at https://github.com.
2. Select **New repository**.
3. Name it `smart-farm-ai`.
4. Choose **Public** if the project is intended to be reviewed without access requests.
5. Do not add a README, `.gitignore`, or licence during repository creation; these are already in this project.
6. Extract the project ZIP and upload the *contents* of the `smart_farm_ai` folder to the repository root. Do not upload the ZIP file itself.
7. Commit the files to the `main` branch.

Alternatively, from a terminal in the extracted project folder, run:

```bash
git init
git add .
git commit -m "Prepare Smart Farm AI for deployment"
git branch -M main
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/smart-farm-ai.git
git push -u origin main
```

Replace `YOUR_GITHUB_USERNAME` with your GitHub username. Install Git for Windows first if the `git` command is not recognized.

## 2. Deploy on Render

1. Sign in at https://render.com using GitHub.
2. Choose **New** → **Blueprint**.
3. Connect the `smart-farm-ai` repository.
4. Render detects `render.yaml`. Review the service and create it.
5. The build downloads and validates the two crop datasets, trains the three models, and runs the unit tests. This can take several minutes because the district dataset is large and model training is CPU-intensive.
6. When the service reports **Live**, open its `https://...onrender.com` URL.

The `render.yaml` sets `SMARTFARM_SESSION_STORAGE=true`. In hosted demo mode, farm records are isolated to each visitor's Streamlit session and are not written to a shared JSON file. Session data is temporary and may be lost when a session ends or the service restarts. This is suitable for a prototype demonstration, not production farmer-data storage.

## 3. Verify the public demo before sharing

Open the public URL in a private/incognito window and test:

- The app loads without an exception.
- A demo farm can be created and appears in that same session.
- The Personal Farm Crop Planner and District Crop Intelligence pages load separately.
- Soil, weather and irrigation pages respond; weather requires external network access.
- The app remains usable when an optional external API is unavailable.
- A second private browser session does not see the first session's farm profile.

Do not enter real personal or sensitive farm records in this public demonstration. The app is not a production multi-user system and does not yet include account authentication or a permanent database.

## 4. Secrets

Do not commit `.env`, API keys, passwords, `farms.json`, or real farmer records. Add any production secrets in Render's environment settings. The Mandi API key is optional; the application can demonstrate its other modules without one.

## 5. Updating the live application

Commit and push changes to `main`. Render will automatically rebuild and redeploy the service from the repository.
