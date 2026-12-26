# Journal review benchmark

A month has about 1,030 journals, and somebody has time to read 50 of them. Which 50? Each file has 33 journals with a risk, 88 that are honest work and look like a risk, and about 900 usual ones. All names and numbers are invented.

## The task

A method gets the journal lines (`Journal_ID, Line, Posted_Date, Ledger_Account, Amount, Source, Created_By, Approved_By, Memo`) and returns the journals in the order in which somebody should read them. Amounts from 50,000 on need a second approval in this company. A method may use that.

Risks, three of each: self approved, paid twice, split in parts, wrong side, an account that is not theirs, late manual revenue, far too large for the account, a strange pair of accounts, nearly the same amount again, an unusual approver, the memo of another account. Some are hidden a little. A wrong side can have the memo "correction".

Honest work: weekend close work, the same amount for two sites, round accruals, accrual reversals, yearly payments, a new colleague, a stand-in for a colleague, no memo.

## The score

The share of the 33 risks in the first 50 journals, as an average of 20 test files. Reading honest work costs a place in the list, and that is the only penalty.

## Results

`python score.py`, 20 test files:

| Method | Found in 50 | Worst to best file | Found in 33 |
|---|---|---|---|
| Journal Review Queue 1.3.0, knows the approval limit | 78% | 67% to 91% | 65% |
| Journal Review Queue 1.3.0 | 74% | 64% to 85% | 61% |
| Far from account | 21% | 12% to 33% | 15% |
| Checklist | 18% | 12% to 27% | 7% |
| Journal Review Queue 1.2.0 | 15% | 12% to 18% | 15% |
| Largest first | 5% | 0% to 9% | 3% |
| Random order | 4% | 0% to 15% | 3% |

- I wrote the data and also [Journal Review Queue](https://github.com/krishnafitech/journal-review-queue). Its version 1.3.0 has rules that were written for most of these risks. Read its number in that light. It is not part of this folder, so `score.py` does not run it; its own `bench/public_benchmark.py` does.
- The first draft of this benchmark had eight kinds of risk, and the new rules found all of them on the practice files. That says little, because I wrote both sides. So I hid some of the risks and added three new kinds while the rules were frozen. The queue then found 61%, and none of the new kinds.
- Two of the new kinds got a rule after that. "The memo of another account" did not, on purpose. The queue finds 2% of them, and reading by chance finds 5%. This is what happens to a risk that nobody has thought of.

## Detectors that know no rule

The lab `journal-anomaly-detector` builds a small network that copies journals and puts first what it cannot copy. The lab shows one file. `python detectors.py` runs the code of the lab on all 20 test files. It needs numpy and about two minutes.

| Method | Found in 50 | Worst to best file |
|---|---|---|
| Checklist of the lab | 21% | 18% to 27% |
| Straight copy with 5 numbers, no training | 38% | 30% to 45% |
| Network, 5 numbers in the middle, 600 steps | 37% | 27% to 45% |
| Network, 20 numbers, 600 steps | 35% | 27% to 42% |
| Network, 30 numbers, 600 steps | 48% | 36% to 58% |
| Network, 60 numbers, 600 steps | 28% | 0% to 42% |
| Network, 60 numbers, 1500 steps | 12% | 0% to 30% |

- The checklist of the lab gives no point for a large amount. So its number is not the one in the table above.
- The small network is no better than a straight copy, which is principal components and needs no training.
- 30 numbers are the best size on these files, also with two other random starts (48%, 49% and 49%). The size was picked by looking at the answers. With 60 numbers the network learns the odd journals by heart, and on one file it finds none of them.
- The checklist and the network with 5 numbers together find 48%, and somebody has to read 82 journals for it.

## Add your method

1. Write a function in `methods.py` that takes the lines and returns all journals, the most important one first, and add it to `METHODS`.
2. Choose its settings with `python score.py --practice`, as often as you like.
3. Run `python score.py` once, and send a pull request with the row for the table. Say what the method uses, and how many versions you tried.

Without Python: sort the journals of `data/company/journal_review/test.csv` in any tool, save their names in a text file with one name in each row, and run `python score.py --file my_list.csv`. A result from this one file is marked as such in the table.

The answers are in the open. Nothing stops a method from cheating.

## What it does not show

The risks are planted, and I chose how often each kind comes. Real ledgers have fewer, and a real finding needs a person who asks for the invoice. A good score is a reason to try a method on a closed month, and no proof that it works there.
