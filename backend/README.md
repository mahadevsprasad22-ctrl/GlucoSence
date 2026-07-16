# GlucoSense Backend

## Local setup
Install Python 3.11+, then from this directory run:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python train_model.py
python app.py
```

The API listens on `http://localhost:5000`. Test it with:

```bash
curl http://localhost:5000/
```

## Render deployment
1. Push the repository to GitHub.
2. In Render, create a **Web Service** using the repository.
3. Set the build command to `pip install -r backend/requirements.txt && python backend/train_model.py`.
4. Set the start command to `gunicorn --chdir backend app:app`.
5. Set `CORS_ORIGINS` to your GitHub Pages URL, such as `https://your-user.github.io`.
6. Copy the deployed service URL into `js/prediction.js` as `window.DIABETES_API_URL`.

The build command trains the model and produces `diabetes_model.pkl` and `scaler.pkl` before the service starts.
