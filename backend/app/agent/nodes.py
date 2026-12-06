"""
NyaayPath — Agent Node Functions

Each function is a LangGraph node that receives AgentState and
returns a partial state update dict.

Nodes:
  - router_node:  reads current_phase and decides which node runs next
  - intake_node:  extracts fields from user message, asks next question
  - analysis_node: runs RAG + jurisdiction/limitation checks
  - guidance_node: provides step-by-step procedure guidance
"""

import json
import logging
import re
import time
import uuid
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

from app.utils.llm import generate_response
from app.utils.language_context import get_language_instruction, resolve_language
from app.utils.rag import retrieve_legal_context, format_context_for_prompt
from app.agent.state import (
    AgentState,
    Phase,
    INTAKE_FIELDS,
    get_missing_fields,
    get_collected_fields,
)

log = logging.getLogger("agent")
_pool = ThreadPoolExecutor(max_workers=3, thread_name_prefix="agent")


# ===================================================================
# ROUTER NODE
# ===================================================================
def router_node(state: AgentState) -> dict:
    """Pass-through node — routing is handled by conditional edges."""
    return {}


def route_by_phase(state: AgentState) -> str:
    """Conditional edge function: route based on current_phase."""
    phase = state.get("current_phase", Phase.INTAKE)
    if phase == Phase.ANALYSIS:
        return "analysis"
    if phase == Phase.GUIDANCE:
        return "guidance"
    return "intake"


# ===================================================================
# INTAKE NODE
# ===================================================================
EXTRACTION_PROMPT = """You are NyaayPath, a friendly Indian legal assistant helping a citizen with a consumer complaint.
Your current task: collect information about the user's issue through natural conversation.

INFORMATION COLLECTED SO FAR:
{collected_json}

INFORMATION STILL NEEDED (field → description):
{missing_descriptions}

CONVERSATION HISTORY:
{history}

USER'S LATEST MESSAGE:
"{user_message}"

YOUR TASK:
1. From the user's latest message, extract any relevant information into the fields listed above.
2. Generate a warm, empathetic response (2-3 sentences max) that:
   - Acknowledges what the user said
   - Briefly confirms any new info you extracted
   - Asks for the NEXT missing piece of information naturally

Respond in this EXACT JSON format and nothing else:
{{
  "extracted_fields": {{
    "field_name": "extracted_value"
  }},
  "confidence": 0.95,
  "response": "Your conversational response here",
  "next_step_hint": "What you are asking the user for next"
}}

RULES:
- `confidence`: Provide a score from 0.0 to 1.0 representing how confident you are that the user provided valid information. If the user says "I don't know" or something completely unrelated, give a low score (<0.6).
- Only extract fields you are CONFIDENT about.
- For "amount", extract as a plain number (e.g., 15000 not "₹15,000").
- For "date_of_incident", extract as a string like "2025-01-15" or "January 2025".
- For "evidence", extract as a comma-separated string (e.g., "Bill/Invoice, Photos").
- For "relief_sought", use one of: Full refund, Replacement, Compensation, Other.
- Do NOT invent information the user did not provide.
- Be friendly and supportive — this person is stressed about a legal issue.
"""


def _format_history(history: list) -> str:
    """Format conversation history for the prompt."""
    if not history:
        return "(No previous messages)"
    lines = []
    for msg in history[-6:]:  # Keep last 6 messages to save tokens
        role = "User" if msg["role"] == "user" else "NyaayPath"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)


def _parse_llm_json(raw: str | dict) -> dict:
    """Best-effort parse of LLM JSON output, handling markdown fences and surrounding prose."""
    if isinstance(raw, dict):
        return raw
    text = str(raw).strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def intake_node(state: AgentState) -> dict:
    """
    Process one user message during the INTAKE phase.
    Extracts fields, updates intake_data, and asks the next question.
    """
    user_message = state["user_message"]
    intake_data = dict(state.get("intake_data", {}))
    history = state.get("conversation_history", [])
    language = resolve_language(state.get("language", "en"))

    missing = get_missing_fields(intake_data)

    # Build the prompt
    collected_json = json.dumps(
        {k: v for k, v in intake_data.items() if v}, indent=2, ensure_ascii=False
    ) or "{}"

    missing_desc = "\n".join(
        f"- {f}: {INTAKE_FIELDS[f]['question']}" for f in missing
    )

    lang_instruction = get_language_instruction(language)
    prompt = lang_instruction + EXTRACTION_PROMPT.format(
        collected_json=collected_json,
        missing_descriptions=missing_desc,
        history=_format_history(history),
        user_message=user_message,
    )

    # Call LLM with fallback support
    llm_output = generate_response(prompt)
    raw_text = llm_output["text"]
    model_used = llm_output["model"]

    # Parse the JSON response
    try:
        parsed = _parse_llm_json(raw_text)
    except Exception as e:
        log.warning("Failed to parse LLM JSON: %s", str(e))
        parsed = {"extracted_fields": {}, "confidence": 0.5, "response": raw_text, "next_step_hint": "Please clarify your last message."}

    try:
        confidence = float(parsed.get("confidence", 1.0))
    except (ValueError, TypeError):
        confidence = 0.5
    
    # Error Recovery: If confidence is low, don't save extracted fields, ask them to clarify
    if confidence < 0.6:
        log.info(f"Low confidence ({confidence}) in extraction. Ignoring extracted data.")
        extracted = {}
    else:
        extracted = parsed.get("extracted_fields", {})

    # Update intake_data with extracted fields
    for field_name, value in extracted.items():
        if field_name in INTAKE_FIELDS and value:
            # Basic validation for amount
            if field_name == "amount":
                try:
                    # Clean up ₹, commas, etc
                    clean_val = re.sub(r'[^\d.]', '', str(value))
                    intake_data[field_name] = float(clean_val) if clean_val else 0.0
                except ValueError:
                    continue
            else:
                intake_data[field_name] = value

    response_text = parsed.get("response", "Could you tell me more about your issue?")
    next_step = parsed.get("next_step_hint", "Waiting for input.")

    # Check if intake is now complete
    new_missing = get_missing_fields(intake_data)
    next_phase = Phase.INTAKE if new_missing else Phase.ANALYSIS

    return {
        "intake_data": intake_data,
        "current_phase": next_phase,
        "response": response_text,
        "confidence": confidence,
        "next_step": next_step if next_phase == Phase.INTAKE else "Proceeding to legal analysis.",
        "model_used": model_used,
        "language": language,
        "conversation_history": [{"role": "assistant", "content": response_text}],
    }


def check_intake_complete(state: AgentState) -> str:
    """Conditional edge after intake: go to analysis or wait for more input."""
    if state.get("current_phase") == Phase.ANALYSIS:
        return "start_analysis"
    return "continue_intake"


# ===================================================================
# ANALYSIS NODE
# ===================================================================
def _determine_jurisdiction(amount: float) -> dict:
    """Determine which Consumer Commission based on claim amount."""
    if amount <= 10_000_000:       # ≤ ₹1 Crore
        return {
            "forum": "District Consumer Disputes Redressal Commission",
            "level": "District",
            "reason": f"Claim amount ₹{amount:,.0f} is under ₹1 Crore",
        }
    elif amount <= 100_000_000:    # ≤ ₹10 Crore
        return {
            "forum": "State Consumer Disputes Redressal Commission",
            "level": "State",
            "reason": f"Claim amount ₹{amount:,.0f} is between ₹1 Crore and ₹10 Crore",
        }
    else:
        return {
            "forum": "National Consumer Disputes Redressal Commission (NCDRC)",
            "level": "National",
            "reason": f"Claim amount ₹{amount:,.0f} exceeds ₹10 Crore",
        }


def _check_limitation(date_str: str) -> dict:
    """Check if the complaint is within the 2-year limitation period (CPA 2019 S.69)."""
    today = datetime.now()
    try:
        # Try multiple date formats
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%B %Y", "%b %Y", "%d %B %Y", "%d %b %Y"):
            try:
                incident_date = datetime.strptime(date_str.strip(), fmt)
                break
            except ValueError:
                continue
        else:
            return {"within_limit": True, "note": f"Could not parse date '{date_str}', assuming within limit."}

        deadline = incident_date + timedelta(days=730)  # ~2 years
        days_remaining = (deadline - today).days

        return {
            "within_limit": days_remaining > 0,
            "incident_date": incident_date.strftime("%Y-%m-%d"),
            "deadline": deadline.strftime("%Y-%m-%d"),
            "days_remaining": max(days_remaining, 0),
            "note": (
                f"{days_remaining} days remaining to file"
                if days_remaining > 0
                else "⚠️ Limitation period may have expired. Consult a lawyer."
            ),
        }
    except Exception as e:
        return {"within_limit": True, "note": f"Date check error: {e}. Assuming within limit."}


ANALYSIS_PROMPT = """You are NyaayPath, a legal analysis engine for Indian consumer disputes.

CASE INFORMATION:
{intake_json}

LEGAL ANALYSIS (pre-computed):
- Jurisdiction: {jurisdiction_forum} ({jurisdiction_reason})
- Limitation Period: {limitation_note}

RELEVANT LEGAL PROVISIONS (from our verified legal database):
{rag_context}

Generate a comprehensive but SIMPLE legal analysis for this citizen. Include:
1. A brief summary of their legal issue (in plain language)
2. Which Consumer Commission they should approach and why
3. Whether they are within the time limit to file
4. What specific sections of law apply to their case (cite from the provisions above)
5. Their recommended next steps (numbered list)

Keep the language simple — the user is NOT a lawyer.
End with: "⚖️ Disclaimer: This is legal information, not legal advice. Please consult a qualified lawyer for specific guidance."
"""


def analysis_node(state: AgentState) -> dict:
    """
    Run full legal analysis using intake data + RAG context.
    This fires automatically when all intake fields are collected.
    """
    import time
    t_total = time.time()
    log.info("=" * 60)
    log.info("[ANALYSIS] Entering ANALYSIS node")

    intake_data = state.get("intake_data", {})
    language = resolve_language(state.get("language", "en"))

    # 1. Determine jurisdiction
    t0 = time.time()
    amount = float(intake_data.get("amount", 0))
    jurisdiction = _determine_jurisdiction(amount)
    log.info("[ANALYSIS] Jurisdiction resolved in %dms: %s", round((time.time()-t0)*1000), jurisdiction["level"])

    # 2. Check limitation period
    t0 = time.time()
    date_str = intake_data.get("date_of_incident", "")
    limitation = _check_limitation(date_str)
    log.info("[ANALYSIS] Limitation check in %dms: within_limit=%s", round((time.time()-t0)*1000), limitation.get("within_limit"))

    # 3. RAG retrieval — search for relevant legal context
    t0 = time.time()
    search_query = (
        f"{intake_data.get('problem_description', '')} "
        f"{intake_data.get('product_category', '')} "
        f"consumer complaint {intake_data.get('relief_sought', '')}"
    )
    log.info("[ANALYSIS] RAG retrieval started (skip_gating=True)...")
    rag_chunks = retrieve_legal_context(query=search_query, top_k=5, skip_gating=True)
    rag_context = format_context_for_prompt(rag_chunks)
    log.info("[ANALYSIS] RAG retrieval complete in %dms: %d chunks retrieved", round((time.time()-t0)*1000), len(rag_chunks))

    # 4. Build analysis prompt with language instruction
    lang_instruction = get_language_instruction(language)
    prompt = lang_instruction + ANALYSIS_PROMPT.format(
        intake_json=json.dumps(intake_data, indent=2, ensure_ascii=False),
        jurisdiction_forum=jurisdiction["forum"],
        jurisdiction_reason=jurisdiction["reason"],
        limitation_note=limitation["note"],
        rag_context=rag_context,
    )

    # 5. Call LLM with fallback support
    t0 = time.time()
    log.info("[ANALYSIS] Calling LLM for analysis generation...")
    llm_output = generate_response(prompt)
    response_text = llm_output["text"]
    model_used = llm_output["model"]
    log.info("[ANALYSIS] LLM responded in %dms via %s", round((time.time()-t0)*1000), model_used)

    # 6. Build structured analysis result
    analysis_result = {
        "jurisdiction": jurisdiction,
        "limitation": limitation,
        "issue_type": intake_data.get("product_category", "consumer_complaint"),
        "rag_sources_used": len(rag_chunks),
    }

    sources = [
        {
            "title": c["act_name"],
            "section": c["section"],
            "snippet": c.get("chunk_text", "")[:150] + "...",
            "score": float(c["relevance_score"])
        }
        for c in rag_chunks
    ]
    
    # Calculate confidence based on RAG retrieval scores
    avg_relevance = sum(s["score"] for s in sources) / len(sources) if sources else 0.5
    final_confidence = min(1.0, max(0.0, avg_relevance))

    total_ms = round((time.time() - t_total) * 1000)
    log.info("[ANALYSIS] Node complete: total=%dms, confidence=%.2f, model=%s, chunks=%d", total_ms, final_confidence, model_used, len(rag_chunks))
    log.info("=" * 60)

    return {
        "current_phase": Phase.GUIDANCE,
        "response": response_text,
        "analysis_result": analysis_result,
        "sources": sources,
        "confidence": final_confidence,
        "next_step": "Awaiting user follow-up questions.",
        "model_used": model_used,
        "language": language,
        "conversation_history": [{"role": "assistant", "content": response_text}],
    }


# ===================================================================
# GUIDANCE NODE
# ===================================================================
GUIDANCE_PROMPT = """You are NyaayPath, a legal guidance assistant for Indian consumer disputes.

CASE CONTEXT:
{intake_json}

ANALYSIS RESULT:
{analysis_json}

USER'S FOLLOW-UP QUESTION:
"{user_message}"

RELEVANT LEGAL PROVISIONS:
{rag_context}

Answer the user's follow-up question based on the case context and legal provisions above.
Be helpful, specific, and cite relevant sections where applicable.
Keep language simple — the user is NOT a lawyer.

If the user asks to generate a document or complaint, let them know that feature is coming soon.

End with: "⚖️ Disclaimer: This is legal information, not legal advice."
"""


def guidance_node(state: AgentState) -> dict:
    """Handle follow-up questions after analysis is complete."""
    user_message = state["user_message"]
    intake_data = state.get("intake_data", {})
    analysis_result = state.get("analysis_result", {})
    language = resolve_language(state.get("language", "en"))

    # RAG retrieval for the follow-up question (gating enabled — skips for non-legal messages)
    rag_chunks = retrieve_legal_context(query=user_message, top_k=3, skip_gating=False)
    rag_context = format_context_for_prompt(rag_chunks)

    lang_instruction = get_language_instruction(language)
    prompt = lang_instruction + GUIDANCE_PROMPT.format(
        intake_json=json.dumps(intake_data, indent=2, ensure_ascii=False),
        analysis_json=json.dumps(analysis_result, indent=2, ensure_ascii=False),
        user_message=user_message,
        rag_context=rag_context,
    )

    llm_output = generate_response(prompt)
    response_text = llm_output["text"]
    model_used = llm_output["model"]

    sources = [
        {
            "title": c["act_name"],
            "section": c["section"],
            "snippet": c.get("chunk_text", "")[:150] + "...",
            "score": float(c["relevance_score"])
        }
        for c in rag_chunks
    ]
    
    # Calculate confidence based on RAG retrieval scores
    avg_relevance = sum(s["score"] for s in sources) / len(sources) if sources else 0.5
    final_confidence = min(1.0, max(0.0, avg_relevance))

    return {
        "current_phase": Phase.GUIDANCE,
        "response": response_text,
        "sources": sources,
        "confidence": final_confidence,
        "next_step": "Awaiting user follow-up questions.",
        "model_used": model_used,
        "language": language,
        "conversation_history": [{"role": "assistant", "content": response_text}],
    }
