"""Named examples for the code edit completion tab. Each pairs a `diff_history` that
establishes a pattern with a `file_content` (marked with a single █ cursor) where the
same pattern should logically continue next — the realistic shape of Mercury Edit 2's
next-edit-prediction capability."""

EDIT_EXAMPLES = [
    {
        "name": "Repeated parameter rename",
        "file_content": '''def flag_all_neighbors(board, row, col):
    for r, c in board.get_neighbors(row, col):
        if board.is_valid(r, c):
            board.flag(r, c)


def clear_all_neighbors(b█, row, col):
    for r, c in b.get_neighbors(row, col):
        if b.is_valid(r, c):
            b.flag(r, c)
''',
        "diff_history": """--- a/solver.py
+++ b/solver.py
@@ -1,4 +1,4 @@
-def flag_all_neighbors(b, row, col):
-    for r, c in b.get_neighbors(row, col):
-        if b.is_valid(r, c):
-            b.flag(r, c)
+def flag_all_neighbors(board, row, col):
+    for r, c in board.get_neighbors(row, col):
+        if board.is_valid(r, c):
+            board.flag(r, c)
""",
    },
    {
        "name": "print → logging migration",
        "file_content": '''import logging

logger = logging.getLogger(__name__)


def process_order(order_id):
    logger.info(f"Processing order {order_id}")
    return True


def cancel_order(order_id):
    █print(f"Cancelling order {order_id}")
    return True
''',
        "diff_history": """--- a/orders.py
+++ b/orders.py
@@ -4,7 +4,7 @@


 def process_order(order_id):
-    print(f"Processing order {order_id}")
+    logger.info(f"Processing order {order_id}")
     return True
""",
    },
    {
        "name": "Add type hints consistently",
        "file_content": '''def add(a: int, b: int) -> int:
    return a + b


def multiply(a, b█):
    return a * b
''',
        "diff_history": """--- a/math_utils.py
+++ b/math_utils.py
@@ -1,4 +1,4 @@
-def add(a, b):
+def add(a: int, b: int) -> int:
     return a + b
""",
    },
]
