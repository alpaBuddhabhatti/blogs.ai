"""Fictional orders only. No payment, email or approval tools."""
import argparse
import asyncio
import json
import os
from pathlib import Path

POLICY = """Demo policy R1. If a parcel is still in transit at least 5 calendar days
after its promised date, recommend refund review. Earlier, check tracking and wait.
R2. If marked delivered but reported missing, open a delivery investigation instead.
R3. If already refunded, check the previous refund first.
R4. If the order cannot be found, ask for the order number again."""
QUESTION = "My order hasn't arrived. Can I get a refund?"
# Simulation dates are fixed so the results do not change tomorrow.
CASES = {
    "A": ("in transit", 4, "WAIT"),
    "B": ("in transit", 5, "REVIEW"),
    "C": ("in transit", 6, "REVIEW"),
    "D": ("delivered", 5, "INVESTIGATE"),
    "E": ("refunded", 5, "CHECK_REFUND"),
    "F": ("unknown", None, "VERIFY_ORDER"),
}


def route(status, days):
    if status == "refunded":
        return "CHECK_REFUND"
    if status == "delivered":
        return "INVESTIGATE"
    if status != "in transit" or days is None:
        return "VERIFY_ORDER"
    return "REVIEW" if days >= 5 else "WAIT"


MESSAGES = {
    "WAIT": "Please check tracking again on day five after the promised date if the parcel is still missing.",
    "REVIEW": "You can request a refund review now. A refund still needs approval.",
    "INVESTIGATE": "Tracking shows delivered. Please contact support to request a delivery investigation.",
    "CHECK_REFUND": "A refund is already recorded. Please check its status with support.",
    "VERIFY_ORDER": "Please check the order number and share it again with support.",
}


def customer_reply(decision):
    return MESSAGES[decision]


async def live(ids):
    from agent_framework.foundry import FoundryChatClient
    from azure.identity import AzureCliCredential
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
    client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                               model=os.environ["FOUNDRY_MODEL"], credential=AzureCliCredential())
    common = "No action has been taken. Never promise a refund. "
    intake = client.as_agent(name="OrderAgent", instructions=common +
        "Report tracking status. Days past promise is today's delay, never a delivery timestamp. No delivery date is available.")
    policy = client.as_agent(name="PolicyAgent", instructions=common + POLICY +
        " Return only the applicable rule ID and its text, including any threshold.")
    reply = client.as_agent(name="ResponseAgent", instructions=common +
        "Draft a customer reply in under 45 words using the supplied facts, rule and required route. "
        "State what should happen next. Do not claim to have escalated or taken action.")
    for case in ids:
        status, days, expected = CASES[case]
        facts = json.dumps(dict(order=case, status=status, days_past_promise=days))
        print("Case", case, flush=True)
        summary = (await intake.run(QUESTION + " " + facts)).text
        print("OrderAgent:", summary, flush=True)
        rule = (await policy.run(QUESTION + " " + facts + " " + summary)).text
        print("PolicyAgent:", rule, flush=True)
        decision = route(status, days)
        print("Python route:", decision, "Expected:", expected, flush=True)
        if decision != expected:
            raise RuntimeError("Unexpected route")
        answer = await reply.run("\n".join([QUESTION, facts, summary, rule, "Required route: " + decision]))
        print("Internal draft only:", answer.text, flush=True)
        print("Customer preview:", customer_reply(decision), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", nargs="+", choices=list(CASES))
    args = parser.parse_args()
    if args.live:
        asyncio.run(live(args.live))
    else:
        for case, (status, days, expected) in CASES.items():
            result = route(status, days)
            print(case, status, days, "expected", expected, "actual", result)
            if result != expected:
                raise SystemExit(1)
