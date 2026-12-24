"""Fictional orders only. No payment, email or approval tools."""
import argparse
import asyncio
import json
import os
from pathlib import Path

import re
from policy_search import documents, search_session


def threshold():
    policy = documents()["refunds.txt"]
    opening = re.search(r"at least (\d+) calendar days", policy)
    waiting = re.search(r"fewer than (\d+) calendar days", policy)
    if not opening or not waiting or opening[1] != waiting[1]:
        raise ValueError("Check R1 and R2 before using this sample policy")
    return int(opening[1])


DAYS = threshold()
RULES = {"WAIT": "R2", "REVIEW": "R1", "INVESTIGATE": "D1",
         "CHECK_REFUND": "R3", "VERIFY_ORDER": "D2"}


def verify_rule(decision, rule_id):
    if RULES.get(decision) != rule_id or decision not in RULES:
        raise ValueError("File Search and order check disagree. Escalate to support.")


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
    return "REVIEW" if days >= DAYS else "WAIT"


MESSAGES = {
    "WAIT": f"Please check tracking again on day {DAYS} after the promised date if the parcel is still missing.",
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
    reply = client.as_agent(name="ResponseAgent", instructions=common +
        "Draft a customer reply in under 45 words using the supplied facts, rule and required route. "
        "State what should happen next. Do not claim to have escalated or taken action.")
    with search_session() as lookup:
        await process(ids, intake, reply, lookup)


async def process(ids, intake, reply, lookup):
    for case in ids:
        status, days, expected = CASES[case]
        facts = json.dumps(dict(order=case, status=status, days_past_promise=days))
        print("Case", case, flush=True)
        summary = (await intake.run(QUESTION + " " + facts)).text
        print("OrderAgent:", summary, flush=True)
        rule_id, rule, source = lookup(QUESTION + " Order record: " + facts +
                                      " Choose the next step based on tracking and days past promise.")
        print("PolicyAgent:", source, rule, flush=True)
        decision = route(status, days)
        verify_rule(decision, rule_id)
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
