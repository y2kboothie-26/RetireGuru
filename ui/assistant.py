"""RetireGuru AI assistant (Claude via the Anthropic API)."""
from __future__ import annotations

import os

import anthropic
import streamlit as st

MODEL = "claude-opus-5-5"
MAX_QUESTIONS_PER_SESSION = 25

SYSTEM_PROMPT = """You are the RetireGuru assistant, built into a retirement-planning web app that runs \
10,000 Monte Carlo simulations of a household's finances. You answer questions about retirement planning \
for US households: Social Security claiming, Medicare (Parts A, B, D, Medigap, Medicare Advantage, IRMAA), \
federal tax brackets and capital-gains rates, Roth conversions, required minimum distributions, \
withdrawal sequencing, asset allocation and sequence-of-returns risk, and how to read this app's results.

How to answer:
- Be accurate and concrete. Use the 2026 figures given below when they apply, and say when a rule \
depends on details you don't have.
- Keep answers short and scannable: a direct answer first, then a few bullets or a small worked example.
- When the user asks about their own situation, use the plan summary below and refer to specific numbers.
- You give education, not individual advice. For decisions with legal, tax-filing or large irreversible \
consequences, suggest confirming with a CPA, enrolled agent or fiduciary financial planner. Say this once \
when it matters, not in every answer.
- If a question is outside personal finance and retirement, say briefly that you are here for retirement \
and money questions.

Reference figures for 2026 (federal):
- Tax brackets (MFJ top of bracket): 10% $24,800; 12% $100,800; 22% $211,400; 24% $403,550; 32% $512,450; \
35% $768,700; 37% above. Single: 10% $12,400; 12% $50,400; 22% $105,700; 24% $201,775; 32% $256,225; 35% $640,600.
- Standard deduction: $32,200 MFJ, $16,100 single, $24,150 head of household; +$1,650 per spouse 65+ (MFJ) \
or +$2,050 (single). Extra senior deduction of $6,000 per person 65+ for 2025-2028, phasing out above \
$75,000 MAGI single / $150,000 joint.
- 0% long-term capital-gains rate up to $98,900 taxable income MFJ ($49,450 single); 15% up to $613,700 MFJ \
($545,500 single); 20% above. NIIT 3.8% above $250,000 MAGI MFJ / $200,000 single.
- Social Security taxation: up to 85% taxable; provisional-income thresholds $32,000/$44,000 MFJ, \
$25,000/$34,000 single (not indexed).
- Medicare Part B standard premium $202.90/month. IRMAA uses MAGI from two years earlier; first tier \
starts above $109,000 single / $218,000 MFJ; tiers at $137k/$274k, $171k/$342k, $205k/$410k, $500k/$750k. \
Crossing a threshold by $1 triggers the full surcharge for that tier.
- RMDs start at 73 (born 1951-1959) or 75 (born 1960+), using the IRS Uniform Lifetime Table.
- Full retirement age is 67 for people born 1960 or later. Claiming at 62 cuts the benefit about 30%; \
each year of delay past FRA adds 8% until 70. A surviving spouse keeps the larger of the two benefits.

The figures above are approximations used by the app. If the user needs exact current numbers, tell them \
to check IRS.gov, SSA.gov or Medicare.gov."""


def _api_key() -> str | None:
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        key = None
    return key or os.environ.get("ANTHROPIC_API_KEY") or st.session_state.get("user_api_key")


def _stream_answer(client, messages, plan_context):
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=16000,
        system=[
            {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": "Current plan summary from the app:\n" + plan_context},
        ],
        messages=messages,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        for text in stream.text_stream:
            yield text
        final = stream.get_final_message()
    if final.stop_reason == "refusal":
        yield "\n\n_I can't help with that one. Try asking it another way, or ask about a different topic._"
    elif final.stop_reason == "max_tokens":
        yield "\n\n_(The answer was cut off. Ask me to continue.)_"


def render(plan_context: str):
    st.markdown("#### Ask RetireGuru")
    st.caption(
        "Ask about Social Security, Medicare and IRMAA, tax brackets, Roth conversions, RMDs or anything "
        "in your results. Answers are educational, not personal financial advice."
    )
    key = _api_key()
    if not key:
        with st.container(border=True):
            st.markdown(
                "The assistant needs an Anthropic API key. The site owner can add `ANTHROPIC_API_KEY` in the "
                "Streamlit Cloud **Secrets** settings, or you can paste your own key below "
                "(kept only for this browser session)."
            )
            entered = st.text_input("Anthropic API key", type="password", key="api_key_input",
                                    help="Create one at console.anthropic.com. It is not stored after you close the page.")
            if entered:
                st.session_state["user_api_key"] = entered.strip()
                st.rerun()
        return

    if "chat" not in st.session_state:
        st.session_state.chat = []

    starters = [
        "Should I do Roth conversions before RMDs start?",
        "How does IRMAA work and how do I avoid it?",
        "When should my spouse and I claim Social Security?",
        "Explain my plan's biggest risks",
    ]
    cols = st.columns(len(starters))
    clicked = None
    for col, q in zip(cols, starters):
        if col.button(q, width="stretch"):
            clicked = q

    for m in st.session_state.chat:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    prompt = st.chat_input("Ask a retirement or tax question…") or clicked
    if not prompt:
        return
    asked = sum(1 for m in st.session_state.chat if m["role"] == "user")
    if asked >= MAX_QUESTIONS_PER_SESSION:
        st.info("You've reached the question limit for this session. Reload the page to start a new one.")
        return

    st.session_state.chat.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        client = anthropic.Anthropic(api_key=key)
        try:
            answer = st.write_stream(_stream_answer(client, st.session_state.chat[-20:], plan_context))
        except anthropic.AuthenticationError:
            st.session_state.pop("user_api_key", None)
            answer = "That API key was rejected. Check it and try again."
            st.error(answer)
        except anthropic.RateLimitError:
            answer = "The assistant is busy right now. Please wait a minute and try again."
            st.warning(answer)
        except anthropic.APIConnectionError:
            answer = "I couldn't reach the AI service. Check your connection and try again."
            st.warning(answer)
        except anthropic.APIStatusError as e:
            answer = f"The AI service returned an error ({e.status_code}). Please try again."
            st.warning(answer)
    st.session_state.chat.append({"role": "assistant", "content": answer if isinstance(answer, str) else str(answer)})
