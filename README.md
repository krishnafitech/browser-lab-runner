# browser-lab-runner

Runs short finance labs in a web browser, with nothing to install. The page loads Python through Pyodide (Python compiled to WebAssembly). A lab is a list of small steps. In each step you read a task, change a few lines of code, press Run, and press Check to see whether the result is right.

Nothing is sent to a server. Progress is kept in your own browser.

## What is in a lab

A step lab is one JSON file in `labs/`:

- `setup`: Python that runs before every step. It reads the data and defines the names the steps use. You can open it on the page.
- `topic`: the finance topic the lab belongs to.
- `steps`: each step has a `title`, a `text`, starter `code`, a `check` (Python asserts), a `hint` and a `solution`.
- A step can also show a `prompt` to copy, and a `paste` box whose text reaches the code as a variable. The AI labs use this: you paste an answer and the code checks it.
- A step with `"lang": "sql"` holds plain SQL. The setup code defines `run_sql(query)`, which prints the answer and returns the rows. The check reads them as `result`.
- `packages`: modules the browser downloads apart. SQL labs need `["sqlite3"]`, about 1.4 MB. The labs on neural networks need `["numpy"]`, about 12 MB.
- `notebook`: optional code that a step needs in a notebook, where earlier steps leave their values behind.
- `data`: files from `data/` that the lab opens by the same relative path.

The older one-file labs (`.py`, run top to bottom) still work and open on `web/free-run.html`.

## Two benchmarks

`benchmarks/budget_errors` tests whether a method can tell a typing error in a budget from a real change. It has the data, the scoring and a table of first results. You can add your own method.

`benchmarks/journal_review` asks which 50 of 1,030 journals somebody should read. 33 have a risk, and 88 are honest work that looks like one. It works the same way.

## The same labs as notebooks

`notebooks/` has every step lab as a Jupyter notebook. Open one in Colab, or download it and run it on your own computer. It loads its data files from this repository and needs no key. `labrunner notebooks labs` makes the files again from `labs/`, so please change a lab there and not in the notebook.

## The same in Excel

`worksheets/` has an Excel file for some labs, for people who do the same job in a spreadsheet. The sheet Work has empty cells and a check next to them, the sheet Solved has the formulas, and the ledger is in the file when the lab needs it. The files so far: `first-python-pnl`, `ledger-to-pnl` and `explain-the-profit-gap`.

`src/labrunner/worksheets.py` builds them, and the tests compare the results with the labs. To build them again you need openpyxl and LibreOffice:

```
pip install -e ".[worksheets]"
labrunner worksheets
```

## Labs

- `first-python-pnl`: a first lab for a reader who has never coded. Names, arithmetic, a list, a percent and one function, on a one-month P&L.
- `read-a-ledger`: open a ledger export, read rows and columns, and set aside the bad lines with a reason.
- `ledger-to-pnl`: add up a ledger by account, build a one-month P&L, and find the account the report forgot.
- `explain-the-profit-gap`: compare the January budget with the ledger, find the line to explain, walk from planned to actual profit, and write the comment from the numbers.
- `report-in-sql`: the January P&L and the budget gap as SQL queries, with a join that drops lines and a join that multiplies them.
- `check-before-you-send`: three checks that tie a report to the ledger, run on four planted mistakes, with what each check finds and misses.
- `variance-basics`: budget vs actual for a reader who has never coded. Variance, percent, a threshold, and the cost center that is most over budget.
- `forecast-last-quarter`: forecast a quarter by run rate, year-to-date average and budget, then score each against the actual.
- `headcount-to-cost`: turn a hiring plan into a salary budget. Headcount against FTE, months paid, and a hiring delay.
- `ai-commentary-check`: an AI assistant writes variance commentary, and you tie every number in the text back to the table.
- `check-every-claim`: a comment that uses only real numbers and is still wrong. The assistant returns its claims with the text, and each one is checked in its own place in the table.
- `measure-the-review`: an assistant looks for bad entries in a ledger, and its answer is scored against a key: found, missed and false alarms, next to simple rules.
- `test-the-rule`: an assistant writes a ledger rule as a Python function, and eight small tests decide whether it can be used. Four faulty rules show what one good result does not prove.
- `question-to-sql`: one question in words gives three different totals. A definition fixes the question, an assistant writes the query, and the answer is tied to the P&L.
- `invoices-to-table`: an assistant copies invoice texts into a table. The sums, the text and the label of each value are checked, and a mistake of the supplier is reported and not repaired.
- `one-monthly-run`: the checks of the earlier labs in a row, from a raw ledger to a comment. The run stops when a correction is not confirmed, when a line is far from budget without an owner, or when the comment does not match the table.
- `twelve-files-one-table`: load twelve monthly cost files whose columns, separators and amounts change during the year, and compare every month with a control total.
- `run-it-again`: the same load runs twice, a corrected and a late file arrive, and one file breaks in the middle. Replace by month, one transaction for each month, and a log of file fingerprints keep the table right.
- `when-names-change`: a cost center is renamed and an account is split in the middle of the year. A mapping table joins both halves, and checks find names without a partner and names with two.
- `files-to-report-table`: one pipeline from twelve files to a report table. Bad files are held with a reason, the next run takes them in when they are repaired, and the report says whether it is complete.
- `beat-the-simple-forecast`: four simple forecasts for the revenue of 2026. Last year times growth beats the straight line, and it is the number a model has to beat.
- `trend-and-season`: a forecast from a line and twelve season factors, tested at 22 points in time, with a range.
- `who-pays-late`: a small logistic regression for late payments. One column looks into the future, and the limit comes from what a mistake costs.
- `know-the-past-by-heart`: nearest neighbours that are almost perfect on old invoices and poor on new ones. Data to learn, to choose and to measure is kept apart.
- `one-neuron`: gradient descent by hand. One neuron finds the price of a parcel from a bad first guess.
- `a-line-that-bends`: a hidden layer in plain Python learns an energy cost that rises on cold and on hot days, and refuses to answer outside the range it has seen.
- `network-against-the-simple-model`: a small neural network forecasts revenue and loses to a line with twelve season factors. Several trainings show the spread.
- `a-tiny-language-model`: a next-word model from 32 comments. It writes fluent sentences, copies more with a longer memory, and gets half of its claims wrong.
- `find-the-rule-first`: a small search over a policy with 14 rules, tested with nine questions, that can also say that nothing was found. The answer of an assistant is checked against the rules it names.
- `measure-the-prompt`: two prompts for variance comments are scored with the same checks, and a plain sentence replaces a comment that fails.
- `an-agent-is-a-loop`: a model, three tools and a loop with a memory, a list of allowed tools and a stop. In the last step an assistant writes the calls.
- `agent-that-investigates`: an agent looks at every cost line and month, is scored against a key of seven planted changes, and every sentence of its report has to name its evidence.
- `regression-without-a-library`: the equations of a regression, elimination, three ways to go wrong, and a standard error. The first lab for people who write code.
- `grow-a-decision-tree`: find the best cut, repeat it, stop in time, print the rules, and compare with a regression.
- `many-small-trees`: a random forest and a boosted model from one small tree, with several seeds.
- `backpropagation-by-hand`: an engine that finds the slope of every weight, about 50 lines, tested against measured slopes.
- `layers-and-depth`: a network with any number of layers as tables, the size of the first weights, and whether depth helps with late invoices.
- `attention-step-by-step`: attention as a weighted average, with the scale, the mask and the places.
- `assemble-a-small-gpt`: words, places, attention and a small network become a language model with 9,936 weights, and each part is tested.
- `train-the-small-model`: the best loss that is possible, the size of a step, learning by heart, and a rule over many words that counting misses.
- `fine-tune-for-one-job`: 20 examples for a new form, what the model brings along, what it forgets, and training only a small part.
- `a-desk-that-answers`: a small service with a search, a number tool and checks around the model. The same file runs as a web service in `apps/finance_desk`.
- `when-parts-fail`: a time limit, a second try, a key against double postings, and a memory with a version.
- `is-it-really-better`: a range around the difference of two methods, compared case by case.
- `many-tries-one-winner`: the best of many useless rules looks good. Tuning without fooling yourself.
- `reproduce-a-paper`: Bates and Granger (1969) on combining forecasts, tested on four years of invented revenue.
- `a-finding-of-my-own`: how many months of errors weights need before they beat a plain average, by simulation.
- `beat-the-benchmark`: 500 budget lines with 60 typing errors and 100 real changes. Build a method, score it, and compare it with the table in `benchmarks/budget_errors`.
- `find-unusual-expenses`: 1,200 expense claims, 18 with one zero too many. From the mean and three deviations to a limit for each category on a scale of times.
- `profit-is-not-cash`: balance sheet and cash flow from the January ledger, and why a month with a profit empties the bank account.
- `journal-anomaly-detector`: a small network that copies journals and lists the ones it cannot copy, against a checklist and a straight copy.
- `search-by-meaning`: word vectors from 1,500 notes, so that a question about a cab finds the rule about taxis.
- `three-companies-one-group`: consolidation for a group of three. Sales to each other, an invoice that only one side has booked, profit that is still in stock, and the owners of the other 20 percent.

## Shared data

All labs use one invented company, Demo Retail Ltd. `data/company/budget_vs_actual.csv` has 12 months, 5 cost centers and 8 accounts, in INR thousand. `src/labrunner/company.py` builds it from a fixed seed, and lists the effects planted in it on purpose. `data/company/sales_positions_2027.csv` has the Sales hiring plan for 2027, one row per position. `data/company/ledger_january.csv` is the January 2026 ledger, and `ledger_january_raw.csv` is the same ledger with six bad lines planted in it. `ledger_january_review.csv` has three more mistakes that simple rules do not look for. `invoices_january.txt` has four supplier invoices as plain text. `monthly/` has the 2026 costs as twelve exports that change their form during the year, and the control totals of the source. `later/` has a corrected October and a December file that breaks in the middle. `mapping/` has the year with new names from July, and the mapping back to the old ones. `pipeline/` has the year for a whole pipeline, with three bad files. `forecast/` has four years of monthly revenue and 900 customer invoices. `network/` has 240 days of delivery and energy cost. `text/` has 32 comments and a policy with 14 rules. `language/` has 500 generated comments and 220 short notes for a small language model. `group/` has the January balances of three companies that trade with each other, and their open invoices. It is not real company data.

```
labrunner data --out data/company
```

## Layout

- `web/` the page: `lab.js`, `lab.css`, `index.html`
- `labs/` the labs and `manifest.json`
- `data/` shared data
- `worksheets/` the Excel files
- `src/labrunner/` the data builder, the checker and the runner
- `tests/` tests

## Run the page locally

From the repo root:

```
python -m http.server 8000
```

Then open `http://localhost:8000/web/`. The first Run downloads the Python runtime (around 10 MB), so it takes a little time on a slow connection. After that the browser caches it.

## Put the labs on another page

```
<div data-lab-runner></div>
<script src="https://cdn.jsdelivr.net/gh/krishnafitech/browser-lab-runner@main/web/lab.js"></script>
```

The script finds the labs and the data from its own address. Add `data-lab="variance-basics"` to show one lab instead of the list. The styles use the page's own colour variables when it defines them.

## Check and run labs from the command line

```
pip install -e .
labrunner list labs
labrunner check labs
labrunner run labs
```

`check` fails when a lab file is missing a field, imports a module the browser cannot load, opens a data file that is not there, or has a step whose check already passes on the starter code or does not pass on the solution.

## Take part

The labs, the code and the data are open and free. Use them, change them and share them. To report a mistake or suggest a lab, open an issue. To add a lab or fix one, send a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) has the steps.

## Add a lab

1. Put a `.json` file in `labs/`.
2. Add an entry with `id` and `file` to `labs/manifest.json`. `"listed": false` keeps a lab off the page.
3. Run `labrunner check labs` and `pytest -q`.

Labs may use the standard library and numpy, pandas, matplotlib, scipy, scikit-learn and statsmodels. The two step labs use the standard library only, so they load fast. Charts are not handled yet.

## Limits

- Needs a modern browser and an internet connection for the first load.
- Code runs on the page itself. A loop that never ends freezes the tab until it is reloaded.
- The page has been tested in desktop Chromium at phone and desktop sizes, not yet on a real phone.

## License

MIT. Copyright (c) 2026 krishnafitech. You may use, change and share this code if you keep the copyright notice. See [LICENSE](LICENSE).
