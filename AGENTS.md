# Using fjell-lib-mongodb 0.1.0 with an agent

A document-level conditional write can protect an Item while multiple clients race to edit it.

**Read first.** Open [FJELL_AGENT.json](FJELL_AGENT.json) beside this file. Check `distribution` against the application before selecting `MongoStore`. Use a checked source revision and its lockfile. A version label alone does not establish registry availability.

Initialize indexes before the race. Exercise child ordering with a different parent in the same isolated collection. A stale conditional removal must leave the complete winning document.

**Skip it when appropriate.** Use the existing collection API if the data has no need for the Fjell envelope or address checks.

**First test.** Submit the stale delete from the losing client. It must not delete the winner. Exercise a malformed stored identity in a separate isolated fixture.

Choose the [API references](agent/api.md), [integration guide](agent/use.md), [verification steps](agent/verify.md) or [task instructions](agent/SKILL.md). Use the source instructions only in a matching checkout. This guidance grants no access or permission to change a service.

---

## Working in the source repository

The following project notes apply to the source checkout. Some commands and links refer to tests or tools omitted from installed packages. Check the cited revision before comparing results.

# Working on python-lib-mongodb

Does one screen need all the registrations under a specific team season? MongoStore keeps one document per Item. It indexes the full parent path, so two teams can each have a registration zero without colliding. An independent player can transfer without rewriting an earlier appearance.

## Decide before coding

Use this collection for primary and contained Items, direct-child pages, insert-only creates and conditional whole-document replacements and removals. The application supplies permissions and lifecycle policy. Calling initialize creates the direct-child index explicitly.

If writes must update multiple records atomically, design the application transaction with the driver. If a point lookup with expiry is sufficient, consider Redis. For aggregates over a frozen export, use a reporting store.

1. Identify the authorized scope, kind, ID type, complete nearest-parent-first path and required operations. A role or label from a URL is insufficient to authorize a read.
2. Read [the runnable example](examples/demo.py) and [playbooks](docs/playbooks.md). Reproduce the smallest relevant case with synthetic data.
3. Add the missing test first. Keep versioned fixtures and existing consumers working. A change to stored bytes needs a new format, a compatibility reader and a reviewed migration.
4. Test the public interface and an error path. Do not turn a missing feature into a quiet fallback. Leave real user records, production environments and release tags alone.
5. Report the revision, runtime, commands, failures, evidence and limits. Keep credentials, full records and physical keys out of logs.

## Verify here

Use Python 3.11+ in a virtual environment. Use an isolated local MongoDB server with permission to create and drop test collections in `fjell_test`. CI uses MongoDB 8. The example runs on a disposable collection named with a random suffix. It removes that collection when finished.

```sh
export FJELL_MONGO_URL=mongodb://127.0.0.1:27017
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

The first team’s 2026 season returns shirts 7, 1, 9 and 4 in token order. This page includes historical registrations, including ones that have ended.

The real-service suite exercises standalone MongoDB. Replica-set failover, sharding, driver encryption and application-specific authorization need their own tests. Guarded removal is a hard delete with no cascade.
