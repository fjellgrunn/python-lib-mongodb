# MongoDB playbooks · Python

## Choose the boundary

Use a MongoDB collection for conditional writes and point reads. Page through direct children by full parent key and child kind.

If writes must update multiple records atomically, design the application transaction with the driver. If a point lookup with expiry is sufficient, consider Redis. For aggregates over a frozen export, use a reporting store.

## Update or change the parent of a record

1. Read the complete key and check permission to access the parent. Authorize an independent reference before following it.
2. For an ordinary field change, call `replace` with the full old and new Item. On conflict, fetch the current record. Preserve the later generation.
3. A different parent gives the record a new identity. When history matters, close the original record conditionally and create a new one with its own complete key. Existing references retain the old key.
4. Each operation covers one document. Use an application transaction or durable reconciliation if both changes must succeed together.

## Probe the limits

- Check the index shape and confirm a one-row page at offset one returns only the second child. Repeat with a different account and another scope.
- Race six clients to create one Item and then replace the winner with six distinct revisions. Verify a single winner each time.
- Damage the stored owner without changing `item`. Point reads and mutations must fail. Keep the original available for inspection. Never fix an unknown owner by inferring it from a display label.
- Capture a referenced record before and after a parent change. Resolve the historical reference by its original key.

## Evidence for review

```sh
export FJELL_MONGO_URL=mongodb://127.0.0.1:27017
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

The direct-child page returns four field values in key order, 7, 1, 9 and 4. It includes historical records under the selected parent.

The real-service suite exercises standalone MongoDB. Replica-set failover, sharding, driver encryption and application-specific authorization need their own tests. Guarded removal is a hard delete with no cascade.

Return the commit, observed pass/fail counts, one positive and one negative case, plus any unverified behavior. Never paste the connection string, document, physical address or customer identifiers.
