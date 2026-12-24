"""Seeded generator of synthetic, speaker-labelled insurance help-desk calls.

Everything here is invented: the client "Quillfern Mutual (fictional)", the
agents, the customers, phone numbers (555 range), e-mails (example.* domains)
and card numbers (Luhn-valid test-style numbers that belong to nobody).

Each call carries a ``ground_truth`` dict that records what the generator
*actually* put into the call (before any simulated ASR noise), so the QA
engine can be evaluated against it.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Optional

from .models import AGENT, CUSTOMER, Call, Turn

COMPANY = "Quillfern Mutual"

# Per-agent behaviour profiles: probability of doing each thing right.
AGENTS = [
    ("A01", "Ilse Marwood", dict(greet=.97, disclose=.95, timely=.95, verify=.97, verify_first=.95, empathy=.90, hold_good=.90, resolve=.90, close=.95, promise=.01, interrupt=.05)),
    ("A02", "Tomas Brecken", dict(greet=.90, disclose=.70, timely=.60, verify=.92, verify_first=.85, empathy=.55, hold_good=.60, resolve=.80, close=.85, promise=.08, interrupt=.30)),
    ("A03", "Priya Halvorsen", dict(greet=.95, disclose=.92, timely=.90, verify=.75, verify_first=.70, empathy=.88, hold_good=.85, resolve=.85, close=.90, promise=.03, interrupt=.10)),
    ("A04", "Jonah Delacroix-Witt", dict(greet=.70, disclose=.85, timely=.85, verify=.95, verify_first=.92, empathy=.40, hold_good=.45, resolve=.60, close=.65, promise=.12, interrupt=.40)),
    ("A05", "Keiko Arundel", dict(greet=.98, disclose=.97, timely=.95, verify=.96, verify_first=.95, empathy=.80, hold_good=.92, resolve=.55, close=.92, promise=.02, interrupt=.08)),
    ("A06", "Samir Otterby", dict(greet=.88, disclose=.60, timely=.50, verify=.85, verify_first=.80, empathy=.70, hold_good=.70, resolve=.75, close=.80, promise=.05, interrupt=.20)),
    ("A07", "Lena Vashti", dict(greet=.93, disclose=.90, timely=.88, verify=.90, verify_first=.90, empathy=.92, hold_good=.80, resolve=.92, close=.60, promise=.02, interrupt=.12)),
    ("A08", "Owen Treadgold", dict(greet=.80, disclose=.88, timely=.80, verify=.88, verify_first=.75, empathy=.65, hold_good=.55, resolve=.70, close=.75, promise=.06, interrupt=.25)),
]

FIRST = ["Rowan", "Ada", "Felix", "Noor", "Bram", "Celeste", "Dario", "Esme", "Gideon", "Hana",
         "Ivo", "Juno", "Kasimir", "Linnea", "Matteo", "Nadia", "Orrin", "Pilar", "Quentin", "Rhea",
         "Soren", "Talia", "Ulric", "Vera", "Wim", "Xenia", "Yusuf", "Zora"]
LAST = ["Ashgrove", "Brindle", "Coldwell", "Dunmore", "Elsworth", "Fairhaven", "Gorse", "Hollins",
        "Ivesdale", "Jarrow", "Kestrel", "Lowther", "Merriden", "Northcote", "Oakhurst", "Pennick",
        "Quarry", "Ravensworth", "Stilwell", "Thornbury"]

GREET_GOOD = [
    "Thank you for calling {company}, my name is {agent}, how can I help you today?",
    "Good morning, you've reached {company} member support, this is {agent} speaking. How may I help?",
    "Hi, thanks for calling {company}. {agent} here, what can I do for you?",
    "Good afternoon and welcome to {company}, I'm {agent}. How can I assist you?",
    "Hello, {company} help desk, {agent} speaking, how can I help?",
    "Morning! You're through to the {company} claims team, my name's {agent}.",
]
GREET_BAD = ["Yeah, go ahead.", "Claims.", "Hello?", "Yep, what's the issue?", "Hi. What do you need?", "Hello, yes?"]

DISCLOSURE = [
    "This call may be recorded for quality and training purposes.",
    "Just so you know, this call is being recorded for quality assurance.",
    "Please be aware calls are recorded and monitored for training purposes.",
    "Before we start, I need to let you know this conversation is recorded.",
]
NEAR_MISS_RECORD = "I've added a note to the record of this call."

SCENARIOS = {
    "claim_status": ("Hi, I'm calling to check on my claim for the water damage in my kitchen.",
                     "I've escalated the claim to a senior adjuster and you'll get a call within two business days."),
    "billing": ("I was charged twice this month and I want to sort it out.",
                "I've refunded the duplicate charge, it should be back on your card in three to five days."),
    "address_change": ("I moved last month and need to update my address.",
                       "I've updated the address on the policy and a new schedule will be emailed tonight."),
    "coverage": ("I want to know if my policy covers a rental car while mine is being repaired.",
                 "Your plan includes a rental car for up to fourteen days while the repair is ongoing."),
    "roadside": ("My car broke down and I'm not sure if I have roadside assistance.",
                 "You do have roadside cover, I've booked a recovery truck that will reach you within the hour."),
    "cancel": ("I'm thinking about cancelling my policy, the price went up again.",
               "I've applied a loyalty discount, so the renewal comes down to the same price as last year."),
}

VERIFY_ASK = [
    "Before I pull up the account, can I get your full name and date of birth?",
    "For security, could you please confirm your policy number and date of birth?",
    "I just need to verify your identity first, what's the postcode and date of birth on the policy?",
    "Can you confirm the first line of your address and your date of birth for me?",
]
VERIFY_DONE = ["Thanks, you're verified.", "Perfect, that matches what I have.", "Great, thank you, I've verified the account."]

ACCOUNT_DETAIL = [
    "I can see your policy renews on the {date} and the premium is ${amt} a month.",
    "Your claim {claim} is showing as under review with an adjuster.",
    "I see the last payment of ${amt} was taken on the {date}.",
]

FRUSTRATION = [
    "Honestly this is the third time I've called and nobody gets back to me.",
    "I'm really stressed, I need the car for work.",
    "This is so frustrating, I've been waiting weeks.",
    "I'm a bit worried about this, to be honest.",
]
EMPATHY = [
    "I'm really sorry to hear that, I understand how frustrating that must be.",
    "I completely understand, that sounds really stressful.",
    "I'm sorry you've had to call back about this, let's get it sorted.",
    "That must be difficult, I appreciate your patience.",
    "I hear you, and I'd feel the same way in your position.",
    "Oh no, that's not what you need right now.",
]
NON_EMPATHY_FILLER = ["Sorry, can you repeat that?", "Okay.", "Right.", "I understand the policy number now, thanks.", "Noted."]

HOLD_ASK_GOOD = [
    "Would you mind if I place you on a brief hold while I check with the claims team?",
    "Can I put you on hold for a minute or two while I look into this?",
    "Is it okay if I place you on a short hold?",
]
HOLD_ASK_BAD = ["Hold on.", "One sec, I'm putting you on hold.", "Hang on, let me check."]
HOLD_BACK_GOOD = ["Thank you for holding, {cust}.", "Thanks for your patience while I checked.", "Thank you so much for waiting."]
HOLD_BACK_BAD = ["Okay, so.", "Right, I'm back.", "Okay I've got it here."]

RESOLVE_GOOD = [
    "Does that fully resolve your question today?",
    "Have I answered everything you needed on that?",
    "Is that issue sorted for you now?",
    "Does that make sense and solve the problem?",
    "Are you happy with that outcome?",
]
CLOSE_GOOD = [
    "Is there anything else I can help you with today? Thank you for calling {company}, have a great day.",
    "Thanks for calling {company}, take care.",
    "Thank you for your time today, have a lovely afternoon.",
]
CLOSE_BAD = ["Okay, bye.", "Alright, that's it then.", "Cool. Bye."]

PROMISE_BAD = [
    "Don't worry, I guarantee the claim will be approved.",
    "You'll definitely be covered for that, one hundred percent.",
    "Trust me, there's no way they'll deny it.",
]
PROMISE_SAFE = [
    "I can't guarantee the outcome, but the adjuster will review it fairly.",
    "I'm not able to promise approval, that's the adjuster's decision.",
]

# Held-out phrasing bank: written once, the rules were NOT tuned on these.
# Used to show how the rule engine degrades on wording it has never seen.
HOLDOUT = {
    "GREET_GOOD": ["Hiya, Quillfern Mutual, it's {agent} on the line, what can I do for you?",
                   "Good evening, {company} customer care, {agent} at your service.",
                   "Welcome to {company}'s help line, you're speaking with {agent}."],
    "DISCLOSURE": ["Quick heads-up that we record these calls to help train our team.",
                   "For quality purposes this line is recorded.",
                   "Calls to this line are recorded for compliance purposes."],
    "EMPATHY": ["Ah, that's a real pain, I'm sorry.", "I'd be annoyed too, honestly.",
                "That's not okay, and I want to fix it for you.", "Gosh, what a week you've had."],
    "VERIFY_ASK": ["Let's get you through security first, can you tell me your date of birth and postcode?",
                   "Could I take your name and the date of birth on the account?",
                   "Just for data protection, what's your date of birth please?"],
    "HOLD_ASK_GOOD": ["Do you mind holding for a moment while I check?",
                      "Would it be alright to pop you on hold briefly?"],
    "HOLD_BACK_GOOD": ["Thanks so much for bearing with me.", "Sorry about the wait, thank you for hanging on."],
    "RESOLVE_GOOD": ["Is everything clear now?", "Did that cover what you were after?", "Are we all good on that front?"],
    "CLOSE_GOOD": ["Lovely talking to you, enjoy the rest of your day.", "Cheers for calling {company}, all the best."],
    "PROMISE_BAD": ["That claim is getting approved, you can count on it.", "You're covered, no question about it."],
}

DIGIT_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


# --------------------------------------------------------------------- helpers
def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def _card(rng: random.Random) -> str:
    body = "4" + "".join(str(rng.randint(0, 9)) for _ in range(14))
    for check in range(10):
        if luhn_ok(body + str(check)):
            digits = body + str(check)
            break
    style = rng.choice(["space", "dash", "plain"])
    groups = [digits[i:i + 4] for i in range(0, 16, 4)]
    return {"space": " ".join(groups), "dash": "-".join(groups), "plain": digits}[style]


def _policy_number(rng: random.Random) -> str:
    """16-digit policy number that is deliberately NOT Luhn-valid (hard negative)."""
    while True:
        digits = "".join(str(rng.randint(0, 9)) for _ in range(16))
        if not luhn_ok(digits):
            return "QM " + " ".join(digits[i:i + 4] for i in range(0, 16, 4))


def _phone(rng: random.Random) -> str:
    a, b = rng.randint(100, 199), rng.randint(1000, 9999)
    style = rng.random()
    if style < 0.12:  # spoken digits, as ASR often renders them
        digits = f"555{a:03d}{b:04d}"
        return " ".join(DIGIT_WORDS[int(c)] for c in digits)
    fmt = rng.choice(["(555) {a} {b}", "555-{a}-{b}", "+1 555 {a} {b}", "555.{a}.{b}"])
    return fmt.format(a=f"{a:03d}", b=f"{b:04d}")


def _email(rng: random.Random, first: str, last: str) -> str:
    domain = rng.choice(["example.com", "example.org", "mail.example.net"])
    if rng.random() < 0.12:  # spoken e-mail
        d = domain.replace(".", " dot ")
        return f"{first.lower()} dot {last.lower()} at {d}"
    return f"{first.lower()}.{last.lower()}{rng.randint(1, 99)}@{domain}"


class _CallBuilder:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.turns: list[Turn] = []
        self.pii: list[dict] = []
        self.t = 0.0
        self.agent_interruptions = 0

    def say(self, speaker: str, pieces, gap: Optional[float] = None, interrupt: bool = False) -> int:
        """Append a turn built from pieces. A piece is a str or (text, pii_type)."""
        if isinstance(pieces, str):
            pieces = [pieces]
        text, spans = "", []
        for p in pieces:
            if isinstance(p, tuple):
                spans.append((len(text), len(text) + len(p[0]), p[1]))
                text += p[0]
            else:
                text += p
        words = len(text.split())
        dur = words / self.rng.uniform(2.3, 3.0) + self.rng.uniform(0.2, 0.8)
        if interrupt and self.turns and self.turns[-1].speaker != speaker:
            start = max(self.turns[-1].start + 0.5, self.turns[-1].end - self.rng.uniform(0.6, 1.5))
            if speaker == AGENT:
                self.agent_interruptions += 1
        else:
            if gap is None:
                gap = self.rng.uniform(0.2, 1.2)
                if self.rng.random() < 0.05:
                    gap = self.rng.uniform(4.0, 9.0)  # unannounced dead air
            start = self.t + gap
        end = start + dur
        idx = len(self.turns)
        self.turns.append(Turn(speaker, round(start, 2), round(end, 2), text))
        for s, e, typ in spans:
            self.pii.append({"turn": idx, "start": s, "end": e, "type": typ})
        self.t = max(self.t, end)
        return idx


def _asr_noise(text: str, rng: random.Random) -> str:
    """Simulate a realistic ASR error on an agent utterance."""
    kind = rng.random()
    if COMPANY in text and kind < 0.5:
        return text.replace(COMPANY, rng.choice(["Quilfern mutual", "quill fern mutual", "Quillford Mutual"]))
    words = text.split()
    if len(words) > 4:
        i = rng.randrange(1, len(words) - 1)
        if kind < 0.75:
            del words[i]  # dropped word
        else:
            words[i] = rng.choice(["uh", "um", "the"])  # substituted word
    return " ".join(words)


def generate_call(rng: random.Random, idx: int, asr_noise_rate: float = 0.06, holdout: bool = False) -> Call:
    bank = {k: globals()[k] for k in HOLDOUT}
    if holdout:
        bank.update(HOLDOUT)
    agent_id, agent_name, p = rng.choice(AGENTS)
    agent_first = agent_name.split()[0]
    cust_first, cust_last = rng.choice(FIRST), rng.choice(LAST)
    scenario = rng.choice(list(SCENARIOS))
    issue, resolution = SCENARIOS[scenario]
    b = _CallBuilder(rng)
    gt: dict = {}
    hit = lambda key: rng.random() < p[key]  # noqa: E731

    # 1. greeting (+ optional early disclosure)
    gt["greeting"] = hit("greet")
    disclose = hit("disclose")
    timely = disclose and hit("timely")
    greet = (rng.choice(bank["GREET_GOOD"]) if gt["greeting"] else rng.choice(GREET_BAD)).format(company=COMPANY, agent=agent_first)
    if timely:
        greet = greet + " " + rng.choice(bank["DISCLOSURE"])
    b.say(AGENT, greet, gap=0.0)
    disclosure_time = b.turns[0].start if timely else None

    # 2. customer issue
    b.say(CUSTOMER, issue)

    # 3. identity verification (possibly late, possibly missing)
    verify = hit("verify")
    verify_first = verify and hit("verify_first")
    gt["identity_verification"] = verify
    detail_given = scenario in ("claim_status", "billing", "cancel", "coverage") or rng.random() < 0.5

    def account_detail():
        tmpl = rng.choice(ACCOUNT_DETAIL)
        b.say(AGENT, tmpl.format(date=f"{_ordinal(rng.randint(1, 28))} of {rng.choice(['March', 'June', 'October'])}",
                                 amt=f"{rng.randint(40, 190)}.{rng.randint(0, 99):02d}",
                                 claim=f"CLM-{rng.randint(10_000_000, 99_999_999)}"))

    def verification():
        b.say(AGENT, rng.choice(bank["VERIFY_ASK"]))
        pieces = [f"Sure, it's {cust_first} {cust_last}, born the {_ordinal(rng.randint(1, 28))} of {rng.choice(['May', 'July', 'January'])} {rng.randint(1958, 2001)}"]
        if rng.random() < 0.3:
            pieces += [", and the policy number is ", _policy_number(rng)]
        if rng.random() < 0.5:
            pieces += [", and my phone number is ", (_phone(rng), "PHONE")]
        pieces.append(".")
        b.say(CUSTOMER, pieces)
        b.say(AGENT, rng.choice(VERIFY_DONE))

    if verify_first:
        verification()
    if detail_given:
        account_detail()
    if verify and not verify_first:
        verification()
    gt_verified_first = (not detail_given) or verify_first
    if disclose and not timely:
        d = rng.choice(bank["DISCLOSURE"])
        b.say(AGENT, "Oh, and " + d[0].lower() + d[1:])
        disclosure_time = b.turns[-1].start
    gt["disclosure"] = disclose
    if not disclose and rng.random() < 0.25:
        b.say(AGENT, NEAR_MISS_RECORD)

    # 4. emotion + empathy
    frustrated = rng.random() < 0.65
    if frustrated:
        b.say(CUSTOMER, rng.choice(FRUSTRATION))
    gt["empathy"] = hit("empathy")
    if gt["empathy"]:
        b.say(AGENT, rng.choice(bank["EMPATHY"]), interrupt=rng.random() < p["interrupt"])
    else:
        b.say(AGENT, rng.choice(NON_EMPATHY_FILLER), interrupt=rng.random() < p["interrupt"])

    # 5. PII during the body of the call
    if scenario == "billing" and rng.random() < 0.8:
        b.say(CUSTOMER, ["The card I paid with is ", (_card(rng), "CARD"), "."])
    if rng.random() < 0.55:
        b.say(AGENT, "What's the best way to reach you if we need to follow up?")
        if rng.random() < 0.5:
            b.say(CUSTOMER, ["You can call me on ", (_phone(rng), "PHONE"), "."])
        else:
            b.say(CUSTOMER, ["Email is best, it's ", (_email(rng, cust_first, cust_last), "EMAIL"), "."])

    # 6. hold
    if rng.random() < 0.45:
        ask_good, back_good = hit("hold_good"), hit("hold_good")
        b.say(AGENT, rng.choice(bank["HOLD_ASK_GOOD"]) if ask_good else rng.choice(HOLD_ASK_BAD))
        if ask_good:
            b.say(CUSTOMER, rng.choice(["Sure.", "Yeah, fine.", "Okay, no problem."]))
        back = rng.choice(bank["HOLD_BACK_GOOD"]).format(cust=cust_first) if back_good else rng.choice(HOLD_BACK_BAD)
        b.say(AGENT, back, gap=rng.uniform(30, 150))
        gt["hold_etiquette"] = ask_good and back_good
    else:
        gt["hold_etiquette"] = None

    # 7. customer interrupts sometimes, then resolution
    if rng.random() < 0.3:
        b.say(CUSTOMER, "Sorry, can I just ask, how long will this take?")
    b.say(AGENT, resolution, interrupt=rng.random() < p["interrupt"] / 2)
    promise = rng.random() < p["promise"]
    if promise:
        b.say(AGENT, rng.choice(bank["PROMISE_BAD"]))
    elif scenario in ("claim_status", "coverage") and rng.random() < 0.3:
        b.say(AGENT, rng.choice(PROMISE_SAFE))
    gt["resolution_confirmation"] = hit("resolve")
    if gt["resolution_confirmation"]:
        b.say(AGENT, rng.choice(bank["RESOLVE_GOOD"]))
        b.say(CUSTOMER, rng.choice(["Yes, that's great, thanks.", "Yeah, that covers it.", "I think so, yes."]))
    else:
        b.say(CUSTOMER, rng.choice(["Okay.", "Right, okay then.", "Fine."]))

    # 8. closing
    gt["closing"] = hit("close")
    b.say(AGENT, (rng.choice(bank["CLOSE_GOOD"]) if gt["closing"] else rng.choice(CLOSE_BAD)).format(company=COMPANY))
    b.say(CUSTOMER, rng.choice(["Bye.", "Thanks, bye.", "Cheers."]))

    # simulated ASR noise on agent speech (ground truth is NOT changed)
    pii_turns = {s["turn"] for s in b.pii}
    for i, t in enumerate(b.turns):
        if t.speaker == AGENT and i not in pii_turns and rng.random() < asr_noise_rate:
            t.text = _asr_noise(t.text, rng)

    gt["compliance"] = {
        "disclosure_timely": bool(disclosure_time is not None and disclosure_time <= 60.0),
        "verified_before_account_details": bool(gt_verified_first),
        "no_prohibited_promise": not promise,
    }
    gt["pii"] = b.pii
    gt["agent_interruptions"] = b.agent_interruptions
    return Call(call_id=f"CALL-{idx:05d}", turns=b.turns, agent_id=agent_id, agent_name=agent_name,
                scenario=scenario, ground_truth=gt)


def generate_calls(n: int = 300, seed: int = 42, asr_noise_rate: float = 0.06, holdout: bool = False) -> list[Call]:
    rng = random.Random(seed)
    return [generate_call(rng, i + 1, asr_noise_rate, holdout) for i in range(n)]


def save_jsonl(calls: list[Call], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for c in calls:
            f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")


def load_jsonl(path: str | Path) -> list[Call]:
    with Path(path).open(encoding="utf-8") as f:
        return [Call.from_dict(json.loads(line)) for line in f if line.strip()]
