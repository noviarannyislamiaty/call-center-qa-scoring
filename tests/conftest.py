import pytest

from callqa.models import Call, Turn
from callqa.synth import generate_calls


def make_call(lines, call_id="T1", agent_id="A99"):
    """lines: list of (speaker, start, end, text)."""
    return Call(call_id=call_id, agent_id=agent_id, agent_name="Test Agent",
                turns=[Turn(s, a, b, t) for s, a, b, t in lines])


@pytest.fixture
def good_call():
    return make_call([
        ("AGENT", 0, 6, "Thank you for calling Quillfern Mutual, my name is Ilse, how can I help you today? This call may be recorded for quality and training purposes."),
        ("CUSTOMER", 7, 12, "Hi, I'm calling to check on my claim."),
        ("AGENT", 13, 18, "For security, could you please confirm your policy number and date of birth?"),
        ("CUSTOMER", 19, 28, "Sure, born the 3rd of May 1984, and my phone number is (555) 014 2231."),
        ("AGENT", 29, 31, "Thanks, you're verified."),
        ("AGENT", 32, 37, "Your claim CLM-48213977 is showing as under review with an adjuster."),
        ("CUSTOMER", 38, 43, "This is so frustrating, I've been waiting weeks."),
        ("AGENT", 44, 49, "I'm really sorry to hear that, I understand how frustrating that must be."),
        ("AGENT", 50, 55, "Would you mind if I place you on a brief hold while I check?"),
        ("CUSTOMER", 56, 57, "Sure."),
        ("AGENT", 110, 112, "Thank you for holding."),
        ("AGENT", 113, 120, "I've escalated the claim and you'll get a call within two business days."),
        ("AGENT", 121, 124, "Does that fully resolve your question today?"),
        ("CUSTOMER", 125, 127, "Yes, thanks."),
        ("AGENT", 128, 132, "Thank you for calling Quillfern Mutual, have a great day."),
    ])


@pytest.fixture
def bad_call():
    return make_call([
        ("AGENT", 0, 1.5, "Yeah, go ahead."),
        ("CUSTOMER", 2, 7, "I want to know if my policy covers a rental car."),
        ("AGENT", 8, 14, "I can see your policy renews on the 12th of March and the premium is $99.10 a month."),
        ("CUSTOMER", 15, 20, "Okay and my card is 4111 1111 1111 1111 if you need it."),
        ("AGENT", 19.0, 22, "Hold on."),
        ("AGENT", 90, 92, "Okay, so."),
        ("AGENT", 93, 97, "Don't worry, I guarantee the claim will be approved."),
        ("AGENT", 98, 99, "Okay, bye."),
    ], call_id="T2")


@pytest.fixture(scope="session")
def synth_calls():
    return generate_calls(120, seed=7)
