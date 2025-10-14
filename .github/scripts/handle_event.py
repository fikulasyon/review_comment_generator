import os, json, requests, sys, pathlib

API = "https://api.github.com"

def gh(method, path, token, **kwargs):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    url = f"{API}{path}"
    r = requests.request(method, url, headers=headers, timeout=30, **kwargs)
    if not r.ok:
        print(f"[GH ERROR] {method} {url} -> {r.status_code}: {r.text}", file=sys.stderr)
        raise SystemExit(1)
    return r.json() if r.text else {}

def post_issue_comment(repo, issue_number, body, token):
    return gh("POST", f"/repos/{repo}/issues/{issue_number}/comments", token, json={"body": body})

def reply_to_review_comment(repo, review_comment_id, body, token):
    # Inline Files-changed thread reply
    return gh("POST", f"/repos/{repo}/pulls/comments/{review_comment_id}/replies", token, json={"body": body})

def load_event():
    p = os.environ.get("GITHUB_EVENT_PATH")
    if not p or not pathlib.Path(p).exists():
        print("[ERR] GITHUB_EVENT_PATH not found", file=sys.stderr)
        raise SystemExit(1)
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    token = os.environ["GITHUB_TOKEN"]
    repo  = os.environ["GITHUB_REPOSITORY"]
    event_name = os.environ.get("GITHUB_EVENT_NAME")
    event = load_event()

    print(f"[INFO] event_name={event_name}")

    # Ignore bot loops
    actor = (event.get("comment") or {}).get("user", {}).get("login", "")
    if actor.endswith("[bot]"):
        print("[INFO] Ignoring bot actor")
        return

    # ----- PR conversation comments -----
    if event_name == "issue_comment":
        issue = event.get("issue") or {}
        if not issue.get("pull_request"):
            print("[INFO] Issue comment not on a PR; ignore.")
            return

        pr_number = issue["number"]
        body = (event.get("comment") or {}).get("body", "") or ""
        cmd = body.strip().lower()

        if cmd == "/accept":
            post_issue_comment(
                repo, pr_number,
                "✅ **Accepted (Demo)** Posting a cleaned-up version as a new PR comment:\n\n> _[MVP placeholder expanded comment]_",
                token
            )
            return

        if cmd == "/revise":
            post_issue_comment(
                repo, pr_number,
                "🔁 **Revised (Demo)**\n\n> _[MVP placeholder alternate wording]_",
                token
            )
            return

        demo = (
            "### ✨ Proposed clearer wording (Demo, no-AI)\n"
            "This is a placeholder response for PR conversation comments.\n"
            "- Be specific (what/where/why)\n"
            "- Offer an actionable next step\n\n"
            "> Reply with `/accept` to post this version, or `/revise` for another variant."
        )
        post_issue_comment(repo, pr_number, demo, token)
        return

    # ----- Inline Files-changed comments -----
    if event_name == "pull_request_review_comment":
        review_cmt = event.get("comment") or {}
        review_comment_id = review_cmt.get("id")
        if not review_comment_id:
            print("[ERR] No review comment id")
            return

        body = (review_cmt.get("body") or "").strip()
        cmd = body.lower()

        if cmd == "/accept":
            reply_to_review_comment(
                repo, review_comment_id,
                "✅ **Accepted (Demo)**\n\n> _[MVP placeholder expanded inline comment]_",
                token
            )
            return

        if cmd == "/revise":
            reply_to_review_comment(
                repo, review_comment_id,
                "🔁 **Revised (Demo)**\n\n> _[MVP placeholder alternate inline wording]_",
                token
            )
            return

        demo_inline = (
            "### ✨ Proposed clearer inline wording (Demo, no-AI)\n"
            "This shows end-to-end **Files changed** integration.\n"
            "- Point to the symbol/line\n"
            "- Suggest a concrete improvement\n\n"
            "> Reply inline with `/accept` or `/revise`."
        )
        reply_to_review_comment(repo, review_comment_id, demo_inline, token)
        return

    print("[INFO] Event not handled by MVP")

if __name__ == "__main__":
    main()
