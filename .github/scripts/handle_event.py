import os, json, requests, sys

API = "https://api.github.com"

def gh(method, path, token, **kwargs):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    r = requests.request(method, f"{API}{path}", headers=headers, **kwargs)
    if not r.ok:
        print(f"[GH ERROR] {r.status_code} {r.text}", file=sys.stderr)
        raise SystemExit(1)
    return r.json() if r.text else {}

def post_issue_comment(repo, issue_number, body, token):
    # PR-level (conversation) comment
    return gh("POST", f"/repos/{repo}/issues/{issue_number}/comments", token, json={"body": body})

def reply_to_review_comment(repo, review_comment_id, body, token):
    # Inline Files-changed thread reply
    # POST /repos/{owner}/{repo}/pulls/comments/{comment_id}/replies
    return gh("POST", f"/repos/{repo}/pulls/comments/{review_comment_id}/replies", token, json={"body": body})

def main():
    token = os.environ["GITHUB_TOKEN"]
    repo  = os.environ["GITHUB_REPOSITORY"]
    event_name = os.environ.get("GITHUB_EVENT_NAME")

    with open(os.environ["GITHUB_EVENT_PATH"], "r", encoding="utf-8") as f:
        event = json.load(f)

    # Avoid loops if we (a bot) triggered this
    actor = (event.get("comment") or {}).get("user", {}).get("login", "")
    if actor.endswith("[bot]"):
        return

    # Two pathways: PR conversation (issue_comment) vs. inline diff (pull_request_review_comment)
    if event_name == "issue_comment":
        issue = event.get("issue") or {}
        if not issue.get("pull_request"):
            return  # ignore non-PR issues
        pr_number = issue["number"]
        body = (event.get("comment") or {}).get("body", "") or ""

        cmd = body.strip().lower()
        if cmd == "/accept":
            post_issue_comment(
                repo, pr_number,
                "✅ **Accepted (Demo)** Posting the improved text as a new PR comment:\n\n> _[MVP placeholder expanded comment goes here]_",
                token
            )
            return
        if cmd == "/revise":
            post_issue_comment(
                repo, pr_number,
                "🔁 **Revised version (Demo)**\n\n> _[MVP placeholder alternate wording goes here]_",
                token
            )
            return

        demo_reply = (
            "### ✨ Proposed clearer wording (Demo, no-AI)\n"
            "This is a placeholder reply for PR conversation comments.\n"
            "- Make the point specific (what/where/why)\n"
            "- Offer a concrete next step\n\n"
            "> Reply with `/accept` to post this version as a new comment,\n"
            "> or `/revise` to see an alternate variant."
        )
        post_issue_comment(repo, pr_number, demo_reply, token)
        return

    if event_name == "pull_request_review_comment":
        # This is an inline Files-changed review comment
        review_cmt = event.get("comment") or {}
        review_comment_id = review_cmt.get("id")
        if not review_comment_id:
            return

        body = review_cmt.get("body", "") or ""
        cmd = body.strip().lower()

        if cmd == "/accept":
            reply_to_review_comment(
                repo, review_comment_id,
                "✅ **Accepted (Demo)**\n\n> _[MVP placeholder expanded inline comment goes here]_",
                token
            )
            return

        if cmd == "/revise":
            reply_to_review_comment(
                repo, review_comment_id,
                "🔁 **Revised version (Demo)**\n\n> _[MVP placeholder alternate inline wording goes here]_",
                token
            )
            return

        # Normal path: someone wrote/edited an inline comment → reply in that inline thread
        demo_inline = (
            "### ✨ Proposed clearer inline wording (Demo, no-AI)\n"
            "This is a placeholder to show end-to-end **Files changed** integration.\n"
            "- Be specific about the symbol/line\n"
            "- Suggest an actionable improvement\n\n"
            "> Reply with `/accept` to post this as a new inline reply,\n"
            "> or `/revise` for an alternate variant."
        )
        reply_to_review_comment(repo, review_comment_id, demo_inline, token)
        return

    # Other events ignored for this MVP
    return

if __name__ == "__main__":
    main()
