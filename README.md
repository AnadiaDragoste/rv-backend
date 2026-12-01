
# RV Maintenance Tracker

A Flask backend API for tracking RV maintenance records.


## Setup (Windows / PowerShell)

1. Clone the repository from GitHub and open the project folder.

   ```powershell
   git clone https://github.com/AnadiaDragoste/rv-backend.git
   cd rv-backend
   ```

2. Create a virtual environment for the project.

   ```powershell
   python -m venv .venv
   ```

3. Activate the virtual environment. If PowerShell blocks the script, temporarily allow it for the current terminal session.

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

4. Install the project dependencies from requirements.txt.

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Create a local `.env` file using `.env.example` as a starting point and replace the placeholder JWT secret with your own secret.

   ```powershell
   Copy-Item .env.example .env
   ```

6. Start the Flask development server.

   ```powershell
   python -m flask --app "rv_tracker:create_app('development')" run
   ```


## Environment variables

Before running the app, copy `.env.example` to `.env` and update the values for your local setup.

```powershell
Copy-Item .env.example .env
```

The project uses these environment variables:

- `DATABASE_URL`: The database connection used during development. It currently uses a local SQLite database.
- `TEST_DATABASE_URL`: The database connection used for testing. It uses an in-memory SQLite database.
- `PRODUCTION_DATABASE_URL`: The database connection used when the app runs in production. Replace the placeholder with the actual production database URL.
- `JWT_SECRET_KEY`: A long, random secret string used to sign authentication tokens. Replace the placeholder with your own secret and keep it private.

The `.env` file is ignored by Git so private settings and secrets aren't uploaded to GitHub.


## Database migrations

This project uses Flask-Migrate to manage changes to the database structure.

I haven't created any database models or migrations yet. Once models are added, I'll use these commands in PowerShell to manage database changes.

1. Initialize the migrations folder. This only needs to be done once for the project.

   ```powershell
   python -m flask --app "rv_tracker:create_app('development')" db init
   ```

2. Generate a new migration after adding or changing database models.

   ```powershell
   python -m flask --app "rv_tracker:create_app('development')" db migrate -m "Add maintenance records table"
   ```

3. Apply the migration to update the database.

   ```powershell
   python -m flask --app "rv_tracker:create_app('development')" db upgrade
   ```

After the migrations folder has been initialized, I only need to generate and apply new migrations when the database models change.


## Running the RV Maintenance Tracker with Docker Compose

### 1. Environment Setup

Create a `.env` file in the project root. This file stores database credentials and JWT settings and should not be committed to Git.

Add these variables:

```dotenv
POSTGRES_PASSWORD=YOUR_DB_PASSWORD
JWT_SECRET_KEY=YOUR_JWT_SECRET
```

A `.env.example` file should contain the same variable names with placeholder values so other developers know what to configure.

The Compose configuration uses these variables to connect the Flask app to PostgreSQL. Inside Docker, the database hostname is `db`, not `localhost`.

The database connection uses this format:

```text
postgresql+psycopg://rvuser:YOUR_DB_PASSWORD@db:5432/rvtracker
```

For this setup, use a database password that does not contain URL-special characters unless they are properly encoded.

### 2. Build and Start Docker Compose

From the project root, run:

```bash
docker build -t rv-tracker .
docker compose up -d
```

This starts two services:

- `web`: Flask application running through Gunicorn.
- `db`: PostgreSQL 16 database with persistent storage.

The API is available at `http://localhost:8000`.

### 3. Run Database Migrations

After the containers are running, apply the database migrations:

```bash
docker compose exec web flask --app rv_tracker db upgrade
```

This creates the required database tables.

### 4. Verify the Application

Check the health endpoint:

```bash
curl -i http://localhost:8000/health
```

Expected response:

```json
{"status":"healthy"}
```

Expected HTTP status: `200 OK`.

Next, test the API:

1. Register a user with `POST /auth/register`.
2. Log in with `POST /auth/login` and save the JWT.
3. Create a maintenance record with `POST /maintenance_records`, using the JWT in the Authorization header.
4. Retrieve records with `GET /maintenance_records?page=1&per_page=10`.

Successful registration and record creation should return `201`, while login and listing records should return `200`.

### 5. Verify Data Persistence

Restart the containers:

```bash
docker compose down
docker compose up -d
```

Log in again if the JWT has expired, then retrieve the maintenance records.

The previously created record should still exist because PostgreSQL uses a named Docker volume.

**Important:** Do not use `docker compose down -v` unless you intend to delete the database volume and its stored data.