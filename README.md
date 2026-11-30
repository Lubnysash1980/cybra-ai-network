# CYBRA AI Network

Small Python project containing a local CYBRA state orchestrator and an asynchronous, file-backed hash-chain prototype.

## Setup

```bash
python -m pip install -r requirements.txt
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Run the examples

```bash
python multyrobotblockcybra.py
python cybra_bot.py health
```

The blockchain data file is stored locally as `blockchain.json` and is excluded from Git.
