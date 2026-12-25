# MongoDB in Python · fjell-lib-mongodb 0.1.0

A document-level conditional write can protect an Item while multiple clients race to edit it.

## Check the fit

Use the existing collection API if the data has no need for the Fjell envelope or address checks.

Document-level atomicity does not freeze a multi-page export. Measure access paths and choose an appropriate snapshot outside the adapter.

## Locate the implementation

In a wheel use the package's guides directory. In a source checkout start at the repository root. Verify the distribution with importlib.metadata before importing application code. The expected entry in the distributed project is `fjell_lib_mongodb/guides/AGENTS.md`. If an older artifact has no guide, compare the version and revision with the [reference checkout](https://github.com/fjellgrunn/python-lib-mongodb/tree/18330d1c7edcd58ba718f96b8cda55d97447c3c2). Use the matching guide as an external reference.

Use a checked source revision and its lockfile. A version label alone does not establish registry availability.

## Start with the public surface

`MongoStore`

Initialize indexes before the race. Exercise child ordering with a different parent in the same isolated collection. A stale conditional removal must leave the complete winning document.

Find the relevant definitions in [the source map](api.md). Inspect [the source example or test](https://github.com/fjellgrunn/python-lib-mongodb/blob/18330d1c7edcd58ba718f96b8cda55d97447c3c2/tests/test_store.py) for concrete argument shapes. Confirm imports with the package's own exports. Avoid paths inside an implementation just because an example can reach them from its source checkout.

## Ask for a bounded change

Use a disposable database. Capture one document in two clients, then race different replacements against the same observed content.

Keep application policy separate from what a library demonstrates. One replacement wins and readback agrees with that result. List children under a second parent and verify no overlap. Confirm the counterexample in [the verification guide](verify.md) before enabling the change.

## Give the agent a starting point

In a project-aware coding tool such as Claude Code, point to the exact installed directory. In ChatGPT, share the contract file, public declarations or cited test, and a small synthetic input. Omit customer data and credentials. Without a runner, ask for a test and label its result as predicted.

> Read the installed fjell-lib-mongodb manifest and FJELL_AGENT.json or the attached copies. State the revision and one reason to skip this dependency. Use a disposable database. Capture one document in two clients, then race different replacements against the same observed content. First propose a failing check. Submit the stale delete from the losing client. It must not delete the winner. Exercise a malformed stored identity in a separate isolated fixture. Use only synthetic data. Ask before any external write or new service. Separate predictions from tests you actually ran. Report driver and server versions, matched counts and a post-race read. Never publish a connection string.

[Read the machine contract](../FJELL_AGENT.json) · [Open the workflow](SKILL.md)
