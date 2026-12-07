# SocialSphere

SocialSphere is an interactive Flask app for exploring social media activity stored in MySQL. Add users, posts, and interactions, then filter and rank posts using database-backed analytics.

## Features

- Summary cards for users, posts, likes, and followers
- Posts ranked by likes, with search and minimum-likes filtering
- Audience table with user search
- Per-post engagement percentages and interactive charts
- Forms to add users and posts and record likes, comments, and shares
- Analysis by date range, minimum metric, and selected ranking metric
- Ranked results, matching-post totals, and a short top-post insight
- Responsive layout for desktop and mobile

## Requirements

- Python 3.10 or later
- MySQL 8.0 or later

## Run locally

### 1. Create and seed the database

Start MySQL, then open `SocialMediaProject.sql` in MySQL Workbench and execute it against a fresh server/database. The script creates `social_media_db`, its tables, and sample data. Run it once; it is not written as a repeatable migration.

### 2. Install Python dependencies

From the project directory, create and activate a virtual environment, then install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell prevents virtual-environment activation, you can skip activation and use `.venv\Scripts\python.exe` for the commands below.

For later starts on Windows, run `.\run-local.ps1` from PowerShell. It creates the virtual environment if needed, installs the listed dependencies, prompts for the MySQL password without echoing it (unless `MYSQL_PASSWORD` is already set in that session), and starts the app. The database setup in step 1 is a one-time task; keep the MySQL server installed and running whenever you use the dashboard.

### 3. Configure the database connection

The app defaults to MySQL on `localhost`, user `root`, and database `social_media_db`. You can override these settings with `MYSQL_HOST`, `MYSQL_USER`, and `MYSQL_DATABASE`. Set the password in the same PowerShell window that will run Flask; this prompts without echoing the password:

```powershell
$secure = Read-Host "MySQL password" -AsSecureString
$env:MYSQL_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
```

For example, to use a dedicated MySQL account instead of `root`:

```powershell
$env:MYSQL_USER = "socialsphere_app"
$env:MYSQL_DATABASE = "social_media_db"
```

After an administrator has created and seeded the schema, use a dedicated app account with only the permissions the interactive dashboard needs:

```sql
CREATE USER 'socialsphere_app'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT SELECT ON social_media_db.users TO 'socialsphere_app'@'localhost';
GRANT SELECT ON social_media_db.posts TO 'socialsphere_app'@'localhost';
GRANT INSERT ON social_media_db.users TO 'socialsphere_app'@'localhost';
GRANT INSERT ON social_media_db.posts TO 'socialsphere_app'@'localhost';
GRANT INSERT ON social_media_db.interactions TO 'socialsphere_app'@'localhost';
GRANT UPDATE (likes, comments, shares) ON social_media_db.posts TO 'socialsphere_app'@'localhost';
```

The app reads dashboard data, inserts submitted users/posts/interactions, and increments the relevant post counter when an interaction is recorded. Enter that account's password at the PowerShell prompt above. Do not commit credentials or paste them into source files.

### 4. Start the dashboard

```powershell
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Stop the server with `Ctrl+C`.

## Use the interactive dashboard

1. Use **Add a user** or **Add a post** to enter records. Required fields and non-negative counts are validated before saving.
2. Use **Record an interaction** to connect an existing user to a post and choose Like, Comment, or Share. The interaction is stored in the `interactions` table, and its post's matching counter is incremented in the same transaction.
3. Use **Analyze posts** to optionally choose a date range, rank by total engagement/likes/comments/shares, set a minimum value, and choose up to 50 results.
4. Review the matching-post count, total selected metric, top-post insight, and ranked results. Leave dates or the minimum blank to include all values for that filter.

The analytics use the counters stored on each post. Adding an interaction updates the appropriate counter; adding a post lets you enter its initial counts directly.

## Run tests

```powershell
python -m unittest discover -s tests
```

The tests use mocked database connections and do not require a running MySQL server.

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `MYSQL_HOST` | `localhost` | MySQL server host |
| `MYSQL_USER` | `root` | MySQL account |
| `MYSQL_PASSWORD` | Empty | MySQL account password |
| `MYSQL_DATABASE` | `social_media_db` | Database name |

## Project layout

```text
.
├── app.py                  # Flask application and MySQL queries
├── index.html              # Dashboard template
├── SocialMediaProject.sql  # Schema and sample data
├── ER-Diagram.md           # Entity-relationship diagram
├── requirements.txt        # Python dependencies
├── tests/
│   └── test_app.py         # Route validation and SQL parameterization tests
└── static/
    ├── script.js           # Search, filtering, and charts
    └── style.css           # Dashboard styling
```

Chart.js is loaded from jsDelivr, so the charts require an internet connection in the browser.

## Troubleshooting

- **Access denied for user:** Confirm `MYSQL_USER` and `MYSQL_PASSWORD` are for the same MySQL account. Set them in the PowerShell session that starts the app.
- **Unknown database or missing table:** Run `SocialMediaProject.sql` on the MySQL server, then restart the app.
- **Can't connect to MySQL server:** Make sure the MySQL service is running and `MYSQL_HOST` points to the correct server.

## GitHub and deployment notes

All submitted values are validated and sent to MySQL with bound parameters; metric expressions are selected from a fixed allowlist rather than accepted as SQL. The Flask development server is intended for local use. Do not expose it publicly or enable Flask debug mode on a production server. Use a production WSGI server, set `FLASK_SECRET_KEY`, and configure database credentials through the deployment environment. The repository ignores virtual environments, Python caches, and local `.env` files; never commit secrets.
