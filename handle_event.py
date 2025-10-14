import os, json, requests

API = "https://api.github.com"

def gh(method, path, token, **kwargs):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    r = requests.request(method, f"{API}{path}", headers=headers, **kwargs)
    if not r.ok:
        raise SystemExit(f"GitHub API error {r.status_code}: {r.text}")
    return r.json() if r.text else {}

def post_issue_comment(repo, issue_number, body, token):
    return gh("POST", f"/repos/{repo}/issues/{issue_number}/comments", token, json={"body": body})

def main():
    token = os.environ["GITHUB_TOKEN"]
    repo  = os.environ["GITHUB_REPOSITORY"]

    # Load webhook payload
    event_path = os.environ["GITHUB_EVENT_PATH"]
    with open(event_path, "r", encoding="utf-8") as f:
        event = json.load(f)

    # Ignore our own bot comments to prevent loops
    actor = event.get("comment", {}).get("user", {}).get("login", "")
    if actor.endswith("[bot]"):
        return

    # Determine if this is an issue_comment on a PR (PRs are "issues" in API)
    issue = event.get("issue")
    pr_comment = bool(issue and issue.get("pull_request"))
    body = (event.get("comment") or {}).get("body", "") or ""

    # Handle only PR threads for MVP
    if not pr_comment:
        return

    pr_number = issue["number"]

    # Slash commands MVP
    cmd = body.strip().lower()
    if cmd == "/accept":
        post_issue_comment(
            repo,
            pr_number,
            "✅ **Accepted.** (Demo) Posting the improved text as a new comment:\n\n> _[MVP placeholder expanded comment goes here]_",
            token,
        )
        return

    if cmd == "/revise":
        post_issue_comment(
            repo,
            pr_number,
            "🔁 **Revised version (Demo):**\n\n> _[MVP placeholder alternate wording goes here]_",
            token,
        )
        return

    # Normal flow: user wrote/edited a comment → we reply with a demo “proposed clearer wording”
    # (No AI here—just a static placeholder so you can see the mechanics.)
    demo_reply = (
        "### ✨ Proposed clearer wording (Demo, no-AI)\n"
        "This is a placeholder to show end-to-end GitHub integration.\n"
        "- Make the point specific (what, where, why).\n"
        "- Offer a concrete next step.\n\n"
        "> Reply with `/accept` to post this version as a new comment,\n"
        "> or `/revise` to see an alternate variant.\n"
        "> (Note: GitHub does not allow bots to edit someone else’s comment.)"
    )

    post_issue_comment(repo, pr_number, demo_reply, token)

if __name__ == "__main__":
    main()
