# Tests worth keeping

For builders, and for the code reviewer as a checklist. Trimmed from `tdd` in [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © 2026 Matt Pocock); the last section is adapted from [superpowers](https://github.com/obra/superpowers) (MIT, © 2025 Jesse Vincent).

## Writing them

- Test what a user or caller sees, through the public way in: an `/api` call, a rendered screen (React Native Testing Library, by role and label). A test should survive a rewrite of the insides.
- One at a time: a failing test, just enough code to pass it, then the next. Don't write all the tests first.
- Work out expected values by hand or from the spec.
- Fake only what's outside the product: payments, email, the clock. Use a real test database, in memory for SQLite. A fake must behave like the real thing: copy its answers from the real docs or a recorded reply.
- Wait for the thing you need, never for a fixed time.

```python
# Good: goes in and out through the API
def test_created_invoice_can_be_read_back(client):
    made = client.post("/api/invoices", json={"days": 2, "rate": 100}).json()
    assert client.get(f"/api/invoices/{made['id']}").json()["total"] == 200

# Bad: the expected value repeats the code, so it can't disagree with it
def test_total():
    assert total(days, rate) == days * rate
```

## Useless tests

- Breaks on a rewrite although nothing changed for the user: mocks our own code, tests private functions, counts calls.
- Checks the database directly instead of reading the result back through the API.
- Can't fail: repeats the code's own sum, or checks the mock itself.
- Tests the framework, or exists only for coverage.

## Before finishing

Imagine each of these breaks. At least one test must fail for each one that applies:

- a wrong value or the wrong branch
- a change that isn't saved
- an empty or default answer
- missing checks for zero, empty, malformed or not-allowed input
