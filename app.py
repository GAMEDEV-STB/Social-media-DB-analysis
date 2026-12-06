import os

from flask import Flask, render_template
import mysql.connector

app = Flask(__name__, template_folder=".")

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "social_media_db")
    )

@app.route("/")
def home():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Get all users
    cursor.execute("SELECT * FROM users ORDER BY followers DESC")
    users = cursor.fetchall()

    # Get all posts
    cursor.execute("SELECT * FROM posts ORDER BY likes DESC")
    posts = cursor.fetchall()

    # Dashboard totals
    total_users = len(users)
    total_posts = len(posts)
    total_likes = sum(post["likes"] for post in posts)
    total_followers = sum(user["followers"] for user in users)

    # Engagement percentages
    analytics = []

    for post in posts:
        total = post["likes"] + post["comments"] + post["shares"]

        if total > 0:
            likes_percent = round(post["likes"] * 100 / total, 2)
            comments_percent = round(post["comments"] * 100 / total, 2)
            shares_percent = round(post["shares"] * 100 / total, 2)
        else:
            likes_percent = 0
            comments_percent = 0
            shares_percent = 0

        analytics.append({
            "content": post["content"],
            "likes_percent": likes_percent,
            "comments_percent": comments_percent,
            "shares_percent": shares_percent
        })

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        users=users,
        posts=posts,
        analytics=analytics,
        total_users=total_users,
        total_posts=total_posts,
        total_likes=total_likes,
        total_followers=total_followers
    )

if __name__ == "__main__":
    app.run(debug=False)
