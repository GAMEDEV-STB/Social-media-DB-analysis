import os
from datetime import date, datetime, time, timedelta

from flask import Flask, flash, redirect, render_template, request, url_for
import mysql.connector

app = Flask(__name__, template_folder=".")
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)

MAX_ANALYSIS_LIMIT = 50
MYSQL_INT_MAX = 2_147_483_647
ANALYSIS_METRICS = {
    "likes": ("likes", "likes"),
    "comments": ("comments", "comments"),
    "shares": ("shares", "shares"),
    "engagement": ("likes + comments + shares", "total engagements"),
}
INTERACTION_COUNTERS = {"L": "likes", "C": "comments", "S": "shares"}


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "social_media_db")
    )


def _parse_datetime(value, label):
    if not value:
        raise ValueError(f"{label} is required.")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M")
    except ValueError:
        raise ValueError(f"Enter a valid {label.lower()}.") from None


def _parse_nonnegative_int(value, label, required=True):
    if not value and not required:
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a whole number.") from None
    if parsed < 0 or parsed > MYSQL_INT_MAX:
        raise ValueError(f"{label} must be between 0 and {MYSQL_INT_MAX}.")
    return parsed


def _parse_positive_id(value, label):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Choose a valid {label.lower()}.") from None
    if parsed <= 0 or parsed > MYSQL_INT_MAX:
        raise ValueError(f"Choose a valid {label.lower()}.")
    return parsed


def _render_dashboard(**extra_context):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM users ORDER BY followers DESC")
        users = cursor.fetchall()
        cursor.execute("SELECT * FROM posts ORDER BY likes DESC")
        posts = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    total_likes = sum(post["likes"] for post in posts)
    analytics = []
    for post in posts:
        total = post["likes"] + post["comments"] + post["shares"]
        analytics.append({
            "content": post["content"],
            "likes_percent": round(post["likes"] * 100 / total, 2) if total else 0,
            "comments_percent": round(post["comments"] * 100 / total, 2) if total else 0,
            "shares_percent": round(post["shares"] * 100 / total, 2) if total else 0,
        })

    context = {
        "users": users,
        "posts": posts,
        "analytics": analytics,
        "total_users": len(users),
        "total_posts": len(posts),
        "total_likes": total_likes,
        "total_followers": sum(user["followers"] for user in users),
        "form_errors": {},
        "form_values": {},
        "analysis": None,
        "analysis_values": {},
    }
    context.update(extra_context)
    return render_template("index.html", **context)


def _save_record(query, values, category, success_message, interaction=None):
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(query, values)
        if interaction:
            post_id, interaction_type = interaction
            counter = INTERACTION_COUNTERS[interaction_type]
            cursor.execute(
                f"UPDATE posts SET {counter} = {counter} + 1 WHERE post_id = %s",
                (post_id,),
            )
        connection.commit()
    except mysql.connector.IntegrityError:
        if connection:
            connection.rollback()
        app.logger.info("Rejected %s submission due to a database constraint.", category)
        return _render_dashboard(
            form_errors={category: "A selected database record is no longer available. Refresh and try again."},
            form_values=request.form.to_dict(),
        ), 400
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        app.logger.exception("Database error while saving %s.", category)
        return _render_dashboard(
            form_errors={category: "The database could not save this record. Check the server logs and try again."},
            form_values=request.form.to_dict(),
        ), 500
    else:
        flash(success_message, "success")
        return redirect(url_for("home"))
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/")
def home():
    return _render_dashboard()


@app.route("/users", methods=["POST"])
def add_user():
    form = request.form
    full_name = form.get("full_name", "").strip()
    username = form.get("username", "").strip()
    try:
        if not full_name or len(full_name) > 100:
            raise ValueError("Name is required and must be 100 characters or fewer.")
        if not username or len(username) > 100:
            raise ValueError("Username is required and must be 100 characters or fewer.")
        created_at = _parse_datetime(form.get("created_at"), "Creation date")
        followers = _parse_nonnegative_int(form.get("followers"), "Followers")
    except ValueError as error:
        return _render_dashboard(
            form_errors={"user": str(error)},
            form_values=form.to_dict(),
        ), 400

    return _save_record(
        "INSERT INTO users (full_name, username, created_at, followers) VALUES (%s, %s, %s, %s)",
        (full_name, username, created_at, followers),
        "user",
        "User added successfully.",
    )


@app.route("/posts", methods=["POST"])
def add_post():
    form = request.form
    content = form.get("content", "").strip()
    try:
        if not content or len(content) > 1000:
            raise ValueError("Post text is required and must be 1000 characters or fewer.")
        created_at = _parse_datetime(form.get("created_at"), "Creation date")
        likes = _parse_nonnegative_int(form.get("likes"), "Likes")
        comments = _parse_nonnegative_int(form.get("comments"), "Comments")
        shares = _parse_nonnegative_int(form.get("shares"), "Shares")
    except ValueError as error:
        return _render_dashboard(
            form_errors={"post": str(error)},
            form_values=form.to_dict(),
        ), 400

    return _save_record(
        "INSERT INTO posts (content, created_at, likes, comments, shares) VALUES (%s, %s, %s, %s, %s)",
        (content, created_at, likes, comments, shares),
        "post",
        "Post added successfully.",
    )


@app.route("/interactions", methods=["POST"])
def add_interaction():
    form = request.form
    try:
        user_id = _parse_positive_id(form.get("user_id"), "User")
        post_id = _parse_positive_id(form.get("post_id"), "Post")
        interaction_type = form.get("type", "")
        if interaction_type not in {"L", "C", "S"}:
            raise ValueError("Choose likes, comments, or shares.")
        created_at = _parse_datetime(form.get("created_at"), "Interaction date")
    except ValueError as error:
        return _render_dashboard(
            form_errors={"interaction": str(error)},
            form_values=form.to_dict(),
        ), 400

    return _save_record(
        "INSERT INTO interactions (user_id, post_id, type, created_at) VALUES (%s, %s, %s, %s)",
        (user_id, post_id, interaction_type, created_at),
        "interaction",
        "Interaction recorded successfully.",
        interaction=(post_id, interaction_type),
    )


def _parse_analysis_values(args):
    start_text = args.get("start_date", "").strip()
    end_text = args.get("end_date", "").strip()
    metric = args.get("metric", "engagement")
    if metric not in ANALYSIS_METRICS:
        raise ValueError("Choose a supported analysis metric.")

    try:
        start_date = date.fromisoformat(start_text) if start_text else None
        end_date = date.fromisoformat(end_text) if end_text else None
    except ValueError:
        raise ValueError("Enter valid start and end dates.") from None
    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date must be on or before end date.")

    minimum = _parse_nonnegative_int(args.get("minimum", ""), "Minimum value", required=False)
    limit = _parse_nonnegative_int(args.get("limit", "10"), "Result limit")
    if limit < 1 or limit > MAX_ANALYSIS_LIMIT:
        raise ValueError(f"Result limit must be between 1 and {MAX_ANALYSIS_LIMIT}.")
    return start_date, end_date, metric, minimum, limit


def _analyze_posts(start_date, end_date, metric, minimum, limit):
    metric_expression, metric_label = ANALYSIS_METRICS[metric]
    conditions = []
    parameters = []
    if start_date:
        conditions.append("created_at >= %s")
        parameters.append(datetime.combine(start_date, time.min))
    if end_date:
        conditions.append("created_at < %s")
        parameters.append(datetime.combine(end_date + timedelta(days=1), time.min))
    if minimum is not None:
        conditions.append(f"({metric_expression}) >= %s")
        parameters.append(minimum)
    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT COUNT(*) AS matching_count, COALESCE(SUM({metric_expression}), 0) AS total_metric "
            f"FROM posts{where_clause}",
            tuple(parameters),
        )
        totals = cursor.fetchone()
        cursor.execute(
            "SELECT post_id, content, created_at, likes, comments, shares, "
            f"({metric_expression}) AS metric_value FROM posts{where_clause} "
            "ORDER BY metric_value DESC, post_id ASC LIMIT %s",
            tuple(parameters + [limit]),
        )
        results = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    return {
        "results": results,
        "matching_count": totals["matching_count"],
        "total_metric": totals["total_metric"],
        "metric_label": metric_label,
        "insight": (
            f'Top result: “{results[0]["content"]}” with {results[0]["metric_value"]} {metric_label}.'
            if results else "No posts match these criteria. Try broadening the filters."
        ),
    }


@app.route("/analyze")
def analyze():
    try:
        start_date, end_date, metric, minimum, limit = _parse_analysis_values(request.args)
    except ValueError as error:
        return _render_dashboard(
            form_errors={"analysis": str(error)},
            analysis_values=request.args.to_dict(),
        ), 400

    analysis = _analyze_posts(start_date, end_date, metric, minimum, limit)
    return _render_dashboard(
        analysis=analysis,
        analysis_values=request.args.to_dict(),
    )


if __name__ == "__main__":
    app.run(debug=False)
