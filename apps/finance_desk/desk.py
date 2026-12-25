import csv
import json
import math
import re
import time

DATA = "company"   # the folder with the data

with open(f"{DATA}/budget_vs_actual.csv", newline="") as f:
    ROWS = [(r["cost_center"], r["account"], int(r["month"][-2:]), int(r["actual"]) - int(r["budget"])) for r in csv.DictReader(f)]
with open(f"{DATA}/text/policy.txt", encoding="utf-8") as f:
    RULES = {n.strip(): f"{title.strip()}. {text.strip()}" for n, title, text in (line.split("|") for line in f)}

CENTERS = sorted({r[0] for r in ROWS})
ACCOUNTS = sorted({r[1] for r in ROWS})
LIMIT = 4          # fewer points than this: no rule was found
LONGEST = 300      # characters in a question
SYNONYMS = {"hotel": "accommodation", "flight": "flights"}


# ---- tools: they read, and nothing else

def words_of(text):
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z]+|\d[\d,]*", text.lower())]


BAGS = {n: set(words_of(text)) for n, text in RULES.items()}
RARE = {w: math.log(len(BAGS) / sum(w in bag for bag in BAGS.values())) for w in set().union(*BAGS.values())}


def find_rule(question):
    # The rule that shares the most rare words with the question, and its points.
    asked = set(words_of(question))
    asked |= {w for word in asked if word in SYNONYMS for w in words_of(SYNONYMS[word])}
    points = {n: sum(RARE[w] for w in asked & bag) for n, bag in BAGS.items()}
    best = max(points, key=points.get)
    return best, points[best]


def gap(center, account=None):
    # Actual minus budget for the year, INR thousand.
    return sum(g for c, a, _, g in ROWS if c == center and account in (None, a))


# ---- the model: reads a question and writes a call. This stand-in uses rules. A real one goes in the same place.

def plan(question):
    center = next((c for c in CENTERS if re.search(rf"\b{c}\b", question)), None)
    account = next((a for a in ACCOUNTS if a.lower() in question.lower()), None)
    if center and re.search(r"budget|gap|actual|above|below", question.lower()):
        return json.dumps({"tool": "gap", "center": center, "account": account})
    return json.dumps({"tool": "policy", "question": question})


# ---- the program around it

def check_call(text):
    # The model writes text. Only a call that is complete and allowed gets through.
    call = json.loads(text)
    if not isinstance(call, dict) or call.get("tool") not in ("gap", "policy"):
        raise ValueError("unknown tool")
    if call["tool"] == "gap":
        if call.get("center") not in CENTERS:
            raise ValueError("unknown cost center")
        if call.get("account") not in (None, *ACCOUNTS):
            raise ValueError("unknown account")
    return call


def answer(question, plan=plan):
    try:
        call = check_call(plan(question))
    except ValueError as e:   # broken JSON is a ValueError as well
        return {"status": "declined", "answer": "I could not work this out.", "source": None, "why": str(e)}
    if call["tool"] == "gap":
        g = gap(call["center"], call.get("account"))
        what = f"{call['account']} of {call['center']}" if call.get("account") else call["center"]
        side = "above" if g > 0 else "below"
        text = f"{what} is INR {abs(g):,} thousand {side} budget for 2026." if g else f"{what} is on budget for 2026."
        return {"status": "ok", "answer": text, "source": "budget_vs_actual.csv"}
    rule, points = find_rule(question)
    if points < LIMIT:
        return {"status": "declined", "answer": "I did not find this in the policy.", "source": None}
    return {"status": "ok", "answer": RULES[rule], "source": rule}


def mask(text):
    # Mail addresses and long numbers do not belong in a log.
    text = re.sub(r"\S+@\S+", "[mail]", text)
    return re.sub(r"\d(?:[ -]?\d){7,}", "[number]", text)


def handle(body, log, plan=plan):
    # One request: bytes in, status code and JSON out. Never an exception.
    start = time.perf_counter()
    question, failure = "", None
    try:
        data = json.loads(body)
        question = data["question"].strip()
        if not question or len(question) > LONGEST:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        code, out = 400, {"error": f"Send JSON with a question of 1 to {LONGEST} characters."}
    else:
        try:
            code, out = 200, answer(question, plan)
        except Exception as e:   # the caller gets no details, the log does
            failure = type(e).__name__
            code, out = 500, {"error": "Something went wrong here."}
    log.append({"code": code, "question": mask(question), "status": out.get("status"), "source": out.get("source"),
                "failure": failure, "ms": round((time.perf_counter() - start) * 1000, 1)})
    return code, out
