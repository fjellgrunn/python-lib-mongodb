# MongoDB playbooks · Python

## Choose the boundary

Does one screen need all the registrations under a specific team season? MongoStore keeps one document per Item. It indexes the full parent path, so two teams can each have a registration zero without colliding. An independent player can transfer without rewriting an earlier appearance.

If writes must update multiple records atomically, design the application transaction with the driver. If a point lookup with expiry is sufficient, consider Redis. For aggregates over a frozen export, use a reporting store.

## A player changes clubs

1. Start from the full registration key. Use the named season and team to qualify it. Follow its player reference only after checking that independent permission.
2. For history, record the end date on the old registration with a conditional replacement. The new registration belongs to a different parent and needs a new create. Never move an old key by editing its locations.
3. A simultaneous contractual change may need a transaction or durable reconciliation. This adapter covers one document at a time. Stop if the workflow demands multi-document atomicity.
4. If only a shirt changes, use the old full Item as the expected value. Set the new business field and event values according to policy. A conflict requires a fresh read and a new decision. Do not overwrite a later generation.

## Probe the limits

- Check the index shape and confirm a one-row page at offset one returns only the second child. Repeat with a different account and another scope.
- Race six clients to create one Item and then replace the winner with six distinct revisions. Verify a single winner each time.
- Damage the stored owner without changing `item`. Point reads and mutations must fail. Keep the original available for inspection. Never fix an unknown owner by inferring it from a display label.
- Capture a registration and a match appearance before and after a transfer. Confirm the old reference remains intact even after the player joins a new team.

## Evidence for review

```sh
export FJELL_MONGO_URL=mongodb://127.0.0.1:27017
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

The first team’s 2026 season returns shirts 7, 1, 9 and 4 in token order. This page includes historical registrations, including ones that have ended.

The real-service suite exercises standalone MongoDB. Replica-set failover, sharding, driver encryption and application-specific authorization need their own tests. Guarded removal is a hard delete with no cascade.

Return the commit, observed pass/fail counts, one positive and one negative case, plus any unverified behavior. Never paste the connection string, document, physical address or customer identifiers.
