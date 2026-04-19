import pytest
from github_client.client import parse_pr_url, parse_raw_diff


def test_parse_pr_url_valid():
    owner, repo, number = parse_pr_url("https://github.com/octocat/hello-world/pull/42")
    assert owner == "octocat"
    assert repo == "hello-world"
    assert number == 42


def test_parse_pr_url_invalid():
    with pytest.raises(ValueError, match="Invalid PR URL"):
        parse_pr_url("https://example.com/not-a-pr")


def test_parse_raw_diff():
    diff = """diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -10,3 +10,5 @@
 def login():
     pass
+    # new code
diff --git a/src/utils.py b/src/utils.py
--- a/src/utils.py
+++ b/src/utils.py
@@ -1,2 +1,3 @@
 def helper():
+    return True
"""
    pr_info = parse_raw_diff(diff)
    assert len(pr_info.changed_files) == 2
    assert pr_info.changed_files[0].filename == "src/auth.py"
    assert pr_info.changed_files[1].filename == "src/utils.py"
    assert pr_info.diff_text == diff
