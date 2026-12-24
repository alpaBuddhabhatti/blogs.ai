import argparse
from policy_search import documents, search_session

CASES = [
    ("In transit, 4 days past the promised date. Can I request a refund review?", "R2"),
    ("In transit, 5 days past the promised date. Can I request a refund review?", "R1"),
    ("Tracking says delivered but my parcel is missing. What next?", "D1"),
    ("Can I claim compensation for a missed birthday?", "UNKNOWN"),
]


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if not args.live:
        for name, body in documents().items():
            print(name, body, sep="\n")
        print("Offline preview only. Use --live for Foundry File Search.")
        return
    with search_session() as ask:
        for question, expected in CASES:
            rule, quote, source = ask(question)
            print(question, flush=True)
            print(f"Expected {expected} | Got {rule} | Source {source}", flush=True)
            print(quote, "\n", flush=True)
            if rule != expected:
                raise ValueError("Unexpected result. Inspect the selected policy.")


if __name__ == "__main__":
    run()
