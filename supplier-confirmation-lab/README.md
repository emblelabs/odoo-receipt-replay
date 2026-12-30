# Reproduce the supplier correction in Odoo 19

For a quick comparison use the [standalone buyer exercise](../skills/odoo-supplier-confirmation/README.md). All four emails and the buyer's actions are fictional. The exercise already includes the saved lines. You can check those without installing anything beyond Python.

This separate developer lab runs real Odoo and PostgreSQL processes. Use a disposable environment you control, without production access or secrets. Do not run it from an agent skill. The database listens only on a temporary local socket. That isolates the database connection but does not sandbox the local executables.

## Verify your copies

1. From a fresh checkout of this repository, record the full revision with `git rev-parse HEAD`. Compare it to the revision you chose on the [company repository](https://github.com/emblelabs/odoo-receipt-replay/commits/main/). Check for a clean `git status --porcelain` and inspect [the runner](run.sh), [scripted buyer](pilot.py) and [stock query](verify.sql).
2. Use an unmodified [Odoo Community source checkout](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f), its Python environment and a PostgreSQL 16 installation from sources you trust. Verify the interpreter, dependencies and PostgreSQL binaries separately. The runner checks the Odoo revision, working tree and tool versions. These checks do not authenticate binaries.
3. From the repository root, as a non-root user, supply the three absolute paths below. Replace the examples with your own trusted local paths.

```sh
ODOO=/path/to/odoo PYTHON=/path/to/venv/bin/python PG_BIN=/path/to/postgresql16/bin bash supplier-confirmation-lab/run.sh
```

The lab installs Purchase and Inventory without demo orders. It compares two proposed delivery schedules, changes the order price, applies the buyer's renewed approval once and retries. The final query joins purchase lines to stock moves. The runner prints a temporary location and stops the database on exit. Inspect the files and discard the disposable environment when finished.

## Compare the result

Expect ten units due by January 11, two due January 15 and zero received. In the printed folder's `run` directory compare `actions.csv` and `lines.csv` against the [recorded decisions](../skills/odoo-supplier-confirmation/actions.csv) and [stock moves](../skills/odoo-supplier-confirmation/lines.csv). To check the exports again from the repository root, run `python3 -B skills/odoo-supplier-confirmation/check.py /path/to/run`.

The [previous combined lab](https://github.com/emblelabs/odoo-receipt-replay/tree/3faf8e7b3413d8b48ca719f321480ba61a72d389/skills/odoo-supplier-confirmation) preserves the historical instructions and source. Those instructions apply only to that revision. This is a sequential sandbox run. It cannot show protection against simultaneous edits or establish customer adoption.
