# Budget error benchmark

Can a method tell a typing error in a budget from a real change? Each file has 500 budget lines. 60 of them have a typing error, 100 have a real change that is no mistake, and 340 are clean. All names and numbers are invented.

## The task

A line has last year and the new budget, twelve months each, and sometimes a comment of the person who typed it. A method returns the names of the lines that it takes for errors.

Typing errors: extra zero, missing zero, sign flipped, the whole year in one month, all months one month late, two digits swapped, another line pasted twice, the line typed in lakh.

Real changes: new project, cost cut, new line, start or end during the year, one-time cost, price step, a yearly payment in another month. Six of ten have a comment that fits. The other lines have a comment now and then that says nothing.

## The score

F1 for each file: `2 x caught / (2 x caught + false flags + missed)`. The result is the average of 20 test files. A flag on a real change counts as much as a flag on a clean line.

## Results

`python score.py`, 20 test files:

| Method | F1 | Worst to best file | Errors found | False flags for each file |
|---|---|---|---|---|
| One rule each | 0.853 | 0.80 to 0.90 | 89% | 11.5 |
| Budget Submission Checker 1.4.0, errors only | 0.822 | 0.76 to 0.86 | 87% | 14.8 |
| The same without comments | 0.805 | 0.74 to 0.84 | 89% | 18.9 |
| Budget Submission Checker 1.3.0, errors only | 0.778 | 0.71 to 0.81 | 87% | 22.1 |
| Z-score | 0.605 | 0.53 to 0.67 | 48% | 6.5 |
| Budget Submission Checker 1.2.0, errors only | 0.542 | 0.49 to 0.59 | 51% | 21.7 |
| Robust z | 0.524 | 0.48 to 0.56 | 76% | 68.1 |
| Within the line | 0.393 | 0.36 to 0.43 | 72% | 118.1 |
| Fixed 50% rule | 0.358 | 0.34 to 0.37 | 96% | 205.8 |

- I wrote the data and the first method. It knows which mistakes to look for, and that is an advantage which no other method has. Read its number in that light.
- [Budget Submission Checker](https://github.com/krishnafitech/budget-submission-checker) 1.2.0 was built for four of the eight errors. It finds 96 to 100 percent of those four, and next to nothing of the other four. Version 1.3.0 got the four missing checks after this first result, so it too knows what to look for. Version 1.4.0 also reads the comments. The checker is not part of this folder, so `score.py` does not run it; its own `bench/budget_errors.py` does.
- Of the pasted lines, about three of ten have no twin left in the file, because the line that was copied has a mistake or a change of its own. Nobody can find those by comparing lines.
- The settings were chosen on the practice files. The test files were scored once.
- A one-time cost without a comment that is about ten times the usual month looks the same as an extra zero. So a score of 1.0 is not possible.

## What the comments hide

In these files a typing error never has a comment that gives a good reason. In real life it can. A method that trusts the comments looks better here than it is. Put a reason on some of the errors and score again before you trust such a method.

## Add your method

1. Write a function in `methods.py` that takes the lines and returns the names of the flagged ones, and add it to `METHODS`.
2. Choose its settings with `python score.py --practice`, as often as you like.
3. Run `python score.py` once, and send a pull request with the row for the table. Say what the method uses, and how many versions you tried.

Without Python: flag the lines of `data/company/benchmark/test.csv` in any tool, save their names in a text file with one name in each row, and run `python score.py --file my_flags.csv`. A result from this one file is marked as such in the table.

The answers are in the open, because the data is made by a program that everybody can read. Nothing stops a method from cheating. For a method that matters I make new files with seeds that nobody has seen.

## Files

- `make.py`: makes a file from a seed. `make(seed)` returns the lines and the answers.
- `methods.py`: the methods of the table.
- `score.py`: the score, the table, and `gap(a, b)`, a range for the difference of two methods.
- `data/company/benchmark/`: one practice file and one test file with their answers.

## What it does not show

The mistakes are planted, one for each line, and I chose how often each kind comes. Real files have fewer mistakes, and some that I have not thought of. A good score here is a reason to try a method on a real budget, and no proof that it works there.
