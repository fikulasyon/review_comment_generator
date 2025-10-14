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
        return None, r.status_code, r.text
    return (r.json() if r.text else {}), r.status_code, r.text

def post_issue_comment(repo, issue_number, body, token):
    return gh("POST", f"/repos/{repo}/issues/{issue_number}/comments", token, json={"body": body})

def reply_to_review_comment_v1(repo, review_comment_id, body, token):
    """Primary: official 'create a reply' endpoint."""
    return gh("POST", f"/repos/{repo}/pulls/comments/{review_comment_id}/replies", token, json={"body": body})

def reply_to_review_comment_v2(repo, pull_number, in_reply_to, body, token):
    """Fallback: create a PR review comment with in_reply_to."""
    payload = {"body": body, "in_reply_to": in_reply_to}
    return gh("POST", f"/repos/{repo}/pulls/{pull_number}/comments", token, json=payload)

def load_event():
    p = os.environ.get("GITHUB_EVENT_PATH")
    if not p or not pathlib.Path(p).exists():
        print("[ERR] GITHUB_EVENT_PATH not found", file=sys.stderr)
        sys.exit(1)
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    token = os.environ["GITHUB_TOKEN"]
    repo  = os.environ["GITHUB_REPOSITORY"]
    event_name = os.environ.get("GITHUB_EVENT_NAME")
    event = load_event()

    print(f"[INFO] event_name={event_name}")

    # Avoid loops on bot comments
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
            post_issue_comment(repo, pr_number,
                "✅ **Accepted (Demo)**\n\n> _[MVP placeholder expanded PR comment]_",
                token)
            return

        if cmd == "/revise":
            post_issue_comment(repo, pr_number,
                "🔁 **Revised (Demo)**\n\n> _[MVP placeholder alternate wording]_",
                token)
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
        pull_number = (event.get("pull_request") or {}).get("number")
        if not review_comment_id or not pull_number:
            print("[ERR] Missing comment id or pull number")
            return

        body = (review_cmt.get("body") or "").strip()
        cmd = body.lower()

        if cmd == "/accept":
            msg = "✅ **Accepted (Demo)**\n\n> _[MVP placeholder expanded inline comment]_"
        elif cmd == "/revise":
            msg = "🔁 **Revised (Demo)**\n\n> _[MVP placeholder alternate inline wording]_"
        else:
            msg = (
                "### ✨ Proposed clearer inline wording (Demo, no-AI)\n"
                "This shows end-to-end **Files changed** integration.\n"
                "- Point to the symbol/line\n"
                "- Suggest a concrete improvement\n\n"
                "> Reply inline with `/accept` or `/revise`."
            )

        # Try official replies endpoint first
        resp, code, text = reply_to_review_comment_v1(repo, review_comment_id, msg, token)
        if resp is None and code == 404:
            print("[WARN] v1 reply endpoint returned 404; trying fallback with in_reply_to…")
            resp2, code2, text2 = reply_to_review_comment_v2(repo, pull_number, review_comment_id, msg, token)
            if resp2 is None:
                print(f"[ERR] Fallback also failed -> {code2}: {text2}", file=sys.stderr)
                sys.exit(1)
        elif resp is None:
            print(f"[ERR] Reply failed -> {code}: {text}", file=sys.stderr)
            sys.exit(1)
        return

    print("[INFO] Event not handled by MVP")

if __name__ == "__main__":
    main()
