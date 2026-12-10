from ai_pr_reviewer.diff import added_lines, is_ignored, new_side_lines, number_lines

PATCH = """\
@@ -1,4 +1,5 @@
 import os
-import sys
+import json
+import re

 def f():
@@ -10,3 +11,3 @@ def g():
     a = 1
-    b = 2
+    b = 3
     return a + b
\\ No newline at end of file
"""


def test_new_side_lines_include_context_and_added_only():
    assert new_side_lines(PATCH) == {1, 2, 3, 4, 5, 11, 12, 13}


def test_added_lines():
    assert added_lines(PATCH) == {2, 3, 12}


def test_empty_patch():
    assert new_side_lines("") == set()


def test_is_ignored_matches_path_and_basename():
    pats = ("*.lock", "dist/*", "package-lock.json")
    assert is_ignored("poetry.lock", pats)
    assert is_ignored("web/package-lock.json", pats)
    assert is_ignored("dist/app.js", pats)
    assert not is_ignored("src/app.py", pats)


def test_number_lines():
    assert number_lines("a\nb") == "1: a\n2: b"
