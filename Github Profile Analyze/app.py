from flask import Flask, render_template, request
import requests
from collections import Counter
from datetime import datetime

app = Flask(__name__)

GITHUB_API = "https://api.github.com"
TIMEOUT = 10  # seconds


def format_date(date_str):
    if not date_str:
        return "Not available"
    dt = datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")
    return dt.strftime("%d %b %Y")


def github_get(url):
    """Simple safe GET request wrapper with timeout"""
    return requests.get(url, timeout=TIMEOUT)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    username = (request.form.get("username") or "").strip()

    if not username:
        return render_template("index.html", error="Please enter a GitHub username.")

    # ------------------ Profile API ------------------
    profile_url = f"{GITHUB_API}/users/{username}"

    try:
        profile_res = github_get(profile_url)
    except Exception:
        return render_template("index.html", error="Network error! Please try again.")

    if profile_res.status_code == 404:
        return render_template("index.html", error="User not found! Please enter a valid GitHub username.")

    if profile_res.status_code == 403:
        return render_template("index.html", error="GitHub API rate limit reached! Try again after some time.")

    if profile_res.status_code != 200:
        return render_template("index.html", error="Something went wrong! Please try again.")

    profile_data = profile_res.json()

    # ------------------ Repos API ------------------
    repos_url = f"{GITHUB_API}/users/{username}/repos?per_page=100"

    try:
        repos_res = github_get(repos_url)
    except Exception:
        return render_template("index.html", error="Network error while fetching repos! Try again.")

    if repos_res.status_code == 403:
        return render_template("index.html", error="GitHub API rate limit reached! Try again later.")

    if repos_res.status_code != 200:
        return render_template("index.html", error="Unable to fetch repositories. Try again later.")

    repos_data = repos_res.json()

    # Remove fork repos (optional but professional)
    non_fork_repos = [r for r in repos_data if not r.get("fork")]

    # Top repos based on stars
    top_repos = sorted(
        non_fork_repos,
        key=lambda x: x.get("stargazers_count", 0),
        reverse=True
    )[:6]

    # Top languages
    lang_list = []
    for repo in non_fork_repos:
        lang = repo.get("language")
        if lang:
            lang_list.append(lang)

    lang_counter = Counter(lang_list)
    top_languages = lang_counter.most_common(6)

    result = {
        "username": username,
        "name": profile_data.get("name") or username,
        "bio": profile_data.get("bio") or "No bio available",
        "avatar": profile_data.get("avatar_url"),
        "followers": profile_data.get("followers", 0),
        "following": profile_data.get("following", 0),
        "public_repos": profile_data.get("public_repos", 0),
        "location": profile_data.get("location") or "Not available",
        "created_at": format_date(profile_data.get("created_at")),
        "profile_link": profile_data.get("html_url"),
        "top_repos": top_repos,
        "top_languages": top_languages
    }

    return render_template("profile.html", data=result)


if __name__ == "__main__":
    app.run(debug=True)
