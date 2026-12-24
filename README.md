# browser-lab-runner

Runs short Python finance labs in a web browser, with nothing to install. The page loads Python through Pyodide (Python compiled to WebAssembly), shows the lab code, lets the learner edit it, and prints the output.

A small command line tool checks the labs before they go on the page: every lab in the manifest exists, parses, and only imports modules the browser runtime can load.

## Layout

- `web/` the page (`index.html`, `app.js`)
- `labs/` the labs and `manifest.json`
- `src/labrunner/` the checker and runner
- `tests/` tests

## Run the page locally

From the repo root:

```
python -m http.server 8000
```

Then open `http://localhost:8000/web/`. The first load downloads the Python runtime (around 10 MB), so it takes a little time on a slow connection. After that the browser caches it.

## Check and run labs from the command line

```
pip install -e .
labrunner list labs
labrunner check labs
labrunner run labs
```

## Add a lab

1. Put a `.py` file in `labs/`.
2. Add an entry with `id`, `title` and `file` to `labs/manifest.json`.
3. Run `labrunner check labs` and `pytest -q`.

Labs may use the standard library and numpy, pandas, matplotlib, scipy, scikit-learn and statsmodels. Plots and file access need extra work in the browser and are not handled yet.

## Limits

- Needs a modern browser and an internet connection for the first load.
- Labs run in the learner's own browser; nothing is sent to a server.

## License

MIT. Copyright (c) 2026 Krishna Singh. You may use, change and share this code if you keep the copyright notice. See [LICENSE](LICENSE).
