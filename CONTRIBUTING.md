# Take part

Anyone can use these labs and add to them. You do not need to be an expert.

## Report or suggest

Open an issue and pick one of the two forms:

- a mistake in a lab
- an idea for a new lab

## Add or change a lab

1. Fork the repo and make a branch.
2. Add or change a `.json` file in `labs/`. The easiest start is a copy of `labs/read-a-ledger.json`.
3. For a new lab, add its `id` and `file` to `labs/manifest.json`.
4. Run the checks:

```
pip install -e .
labrunner check labs
labrunner notebooks labs
pytest -q
```

   If the lab has a file in `worksheets/` and its data changed, run `labrunner worksheets` too. It needs `pip install -e ".[worksheets]"` and LibreOffice.

5. Send a pull request. Say what the lab builds and how you checked the numbers.

## What makes a good lab

- It builds one finance result, in three to five small steps.
- Each step asks for one small change.
- Every number can be checked again from the data file.
- The check fails on the starter code and passes on the solution.

## Data

Use invented data only. Do not add client data, employer data or personal data, also not a changed copy of it. If the data is new, include the code that makes it.

## License

The repo uses the MIT license. When you send a pull request, you agree that your work is shared under the same license.
