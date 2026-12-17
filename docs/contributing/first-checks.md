# Run your first checks

In this tutorial you get the repository and run the checks that need no special tools.
At the end you know that your copy is complete and consistent.

You need Git, Python 3.12 or later, and pip 25.1 or later. Allow about 15 minutes.

## Get the repository

1. Clone the repository into a folder with the name `lumnal`:

   ```sh
   git clone https://github.com/spoorcc/busy-light.git lumnal
   ```

2. Go into the folder:

   ```sh
   cd lumnal
   ```

## Check the documents

1. Check that every requirement, decision and test case has its links:

   ```sh
   python3 -I scripts/check_traceability.py
   ```

   The last line reports 0 errors.

2. Check the writing style of the user documents and of this site:

   ```sh
   python3 -I scripts/check_docs_style.py
   ```

   The command reports `docs style: no findings`.

## Run the Python tests

1. Make a virtual environment:

   ```sh
   python3 -m venv .venv
   ```

2. Activate it:

   ```sh
   . .venv/bin/activate
   ```

3. Install the test tools:

   ```sh
   pip install --group hw --group dev
   ```

4. Run the tests:

   ```sh
   pytest
   ```

Some tests are skipped when `ngspice`, KiCad or FreeCAD is not installed. A skipped test is not a passed test.
If a test fails, read the first failure and check that your copy has no local changes.

## Next step

Read [how the system fits together](../site/explanation/system.md).
