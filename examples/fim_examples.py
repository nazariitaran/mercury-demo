"""Named prefix/suffix examples for the fill-in-the-middle tab."""

FIM_EXAMPLES = [
    {
        "name": "JavaScript — debounce utility",
        "prefix": """// Returns a debounced version of `fn` that waits `delayMs` after the last call
// before actually invoking `fn`.
function debounce(fn, delayMs) {
""",
        "suffix": """
}

const onResize = debounce(() => console.log("resized"), 200);
window.addEventListener("resize", onResize);
""",
    },
    {
        "name": "Python — parse an ISO-8601 timestamp",
        "prefix": '''import datetime


def parse_iso_timestamp(value: str) -> datetime.datetime:
    """Parse an ISO-8601 timestamp string into an aware datetime.
''',
        "suffix": '''

if __name__ == "__main__":
    print(parse_iso_timestamp("2024-01-15T09:30:00+00:00"))
''',
    },
    {
        "name": "Python — memoized Fibonacci",
        "prefix": '''from functools import lru_cache


@lru_cache(maxsize=None)
def fibonacci(n: int) -> int:
    """Return the nth Fibonacci number, memoized for speed."""
''',
        "suffix": '''

for i in range(10):
    print(fibonacci(i))
''',
    },
    {
        "name": "SQL — ranking window function",
        "prefix": """-- orders(id, customer_id, amount, created_at)
-- Rank each customer's orders by amount, most expensive first.
SELECT
    id,
    customer_id,
    amount,
""",
        "suffix": """
FROM orders
ORDER BY customer_id, order_rank;
""",
    },
]
