"""The early-access notification mail: readable, escaped, and it never costs a lead.

Everything in the mail is typed by an anonymous visitor, so the production function is exercised
with hostile input (RULE 7b: invoke the real object, not a copy of its logic)."""
from app.api import signup_service as s

SUB = {"name": "Test Applicant", "email": "applicant@example.com", "company": "Example Co", "agent_name": "JR",
       "agent_does": "assistant", "api_endpoint": "", "auth": "", "capabilities": "?",
       "notes": "<script>alert(1)</script>\nline two", "ts": "2026-12-11T22:56:41.352173+00:00"}


def test_hostile_input_is_escaped_and_endpoint_is_never_a_link():
    sub = dict(SUB, api_endpoint="https://x.example/chat\"><a href=evil>", name='Ev"il')
    subject, text, html = s._render_early_access(sub)
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<a href=evil>" not in html
    assert html.count("<a href=") == 1  # only the reply button is a link
    assert "\n" not in subject


def test_missing_endpoint_is_stated():
    _, text, html = s._render_early_access(SUB)
    assert "Endpoint given: NO" in text and "Endpoint given: NO" in html
    _, text2, _ = s._render_early_access(dict(SUB, api_endpoint="https://x.example/chat"))
    assert "Endpoint given: YES" in text2


def test_paid_grade_event_keeps_the_plain_json_body(monkeypatch):
    sent = []
    monkeypatch.setattr(s, "_notify_agentmail", lambda subject, body, html=None, reply_to=None: sent.append((body, html, reply_to)) or True)
    s._notify({"event": "PAID GRADE", "email": "a@b.co"})
    assert sent and sent[0][1] is None and sent[0][2] is None and "PAID GRADE" in sent[0][0]


def test_early_access_uses_html_and_reply_to(monkeypatch):
    sent = []
    monkeypatch.setattr(s, "_notify_agentmail", lambda subject, body, html=None, reply_to=None: sent.append((html, reply_to)) or True)
    s._notify(SUB)
    assert sent[0][0] and sent[0][1] == "applicant@example.com"


def test_a_rendering_failure_still_sends_the_old_mail(monkeypatch):
    sent = []
    monkeypatch.setattr(s, "_render_early_access", lambda sub: 1 / 0)
    monkeypatch.setattr(s, "_notify_agentmail", lambda subject, body, html=None, reply_to=None: sent.append(body) or True)
    s._notify(SUB)
    assert sent and "Test Applicant" in sent[0]
