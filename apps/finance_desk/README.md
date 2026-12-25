# Finance desk

A small service that answers two kinds of questions: what a cost center is above or below budget, and what the travel and purchase policy says. It names the source of each answer, and it declines when it finds nothing. Standard library only.

```
python apps/finance_desk/server.py
curl -d '{"question": "How far is Software of IT from budget?"}' http://127.0.0.1:8000/ask
```

- `desk.py`: the tools, the plan, the checks and the log.
- `server.py`: the web service, with `/ask` and `/health`.
- `Dockerfile`: builds an image with the service and its two data files.

`plan(question)` stands in for a language model. It returns a call as JSON text. To use a real model, replace this one function. `check_call` tests what it writes, whoever wrote it.

There is no login and no encryption. Put it behind something that has both before other people can reach it. The data is invented.
