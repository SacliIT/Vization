from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import check_password_hash
from database import init_db, create_user, get_user_by_username
from functools import wraps
from youtube_utils import extract_video_id, get_video_info, get_transcript
from ai_utils import summarize_transcript
from database import (
    init_db, create_user, get_user_by_username,
    save_summary, get_user_summaries, get_summary_by_id, delete_summary,
)
from datetime import datetime, timedelta
from database import (
    init_db, create_user, get_user_by_username,
    save_summary, get_user_summaries, get_summary_by_id,
    delete_summary, count_user_summaries, count_user_summaries_since,
)

app = Flask(__name__)
app.secret_key = "palitan-mo-ito-ng-mahaba-at-random-na-text"
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

init_db()

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.template_filter("localtime")
def localtime(value):
    try:
        utc_time = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        ph_time = utc_time + timedelta(hours=8)
        return ph_time.strftime("%b %d, %Y %I:%M %p")
    except (ValueError, TypeError):
        return value

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/about")
def about():
    return "This is the YouTube Video Summarizer for IT Students"

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if not username or not email or not password:
            flash("Please fill in all fields.", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif password != confirm_password:
            flash("Passwords do not match.", "danger")
        else:
            created = create_user(username, email, password)
            if created:
                flash("Account created! You can now log in.", "success")
                return redirect(url_for("login"))
            else:
                flash("Username or email already exists.", "danger")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        user = get_user_by_username(username)

        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid username or password.", "danger")
        else:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    total = count_user_summaries(user_id)
    last_week = datetime.utcnow() - timedelta(days=7)
    weekly_total = count_user_summaries_since(user_id, last_week.strftime("%Y-%m-%d %H:%M:%S"))
    recent = get_user_summaries(user_id, limit=5)
    return render_template("dashboard.html", total=total, weekly_total=weekly_total, recent=recent)

@app.route("/summarize", methods=["GET", "POST"])
@login_required
def summarize():
    video = None
    transcript = None

    if request.method == "POST":
        url = request.form["url"].strip()

        video_id = extract_video_id(url)
        if video_id is None:
            flash("Please enter a valid YouTube link.", "danger")
            return render_template("summarize.html")

        video = get_video_info(video_id)
        if video is None:
            flash("Could not find that video. It may be private or unavailable.", "danger")
            return render_template("summarize.html")

        transcript, error = get_transcript(video_id)
        if error:
            flash(error, "danger")
        else:
            summary, ai_error = summarize_transcript(transcript)
            if ai_error:
                flash(ai_error, "danger")
            else:
                new_id = save_summary(session["user_id"], video, transcript, summary)
                flash("Summary saved to your history!", "success")
                return redirect(url_for("view_summary", summary_id=new_id))

    return render_template("summarize.html", video=video)

@app.route("/summary/<int:summary_id>")
@login_required
def view_summary(summary_id):
    record = get_summary_by_id(summary_id, session["user_id"])
    if record is None:
        abort(404)
    return render_template("summary.html", record=record)


@app.route("/history")
@login_required
def history():
    summaries = get_user_summaries(session["user_id"])
    return render_template("history.html", summaries=summaries)

@app.route("/delete/<int:summary_id>", methods=["POST"])
@login_required
def delete_summary_route(summary_id):
    deleted = delete_summary(summary_id, session["user_id"])

    if deleted:
        flash("Summary deleted.", "success")
    else:
        flash("Summary not found.", "danger")

    return redirect(url_for("history"))

if __name__ == "__main__":
    app.run(debug=True)