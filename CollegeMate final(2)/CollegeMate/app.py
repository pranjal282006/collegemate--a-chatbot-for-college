"""
CollegeMate Flask backend: KB-based chatbot with intent detection and friendly responses.
"""
import json
import os
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from flask import Flask, render_template, request, jsonify

from intent import detect_intent

app = Flask(__name__)

# Load knowledge base once at startup (path relative to app root)
APP_ROOT = os.path.dirname(os.path.abspath(__file__))
KB_PATH = os.path.join(APP_ROOT, "data", "knowledge_base.json")
KNOWLEDGE_BASE = None


def load_knowledge_base():
    global KNOWLEDGE_BASE
    try:
        with open(KB_PATH, "r", encoding="utf-8") as f:
            KNOWLEDGE_BASE = json.load(f)
    except Exception as e:
        KNOWLEDGE_BASE = {}
        print(f"Warning: Could not load knowledge base: {e}")


def build_reply(intent: str, message: str) -> str:
    """Build a friendly, KB-grounded reply for the detected intent."""
    kb = KNOWLEDGE_BASE or {}
    if not kb:
        return "Sorry, our knowledge base is not available at the moment. Please try again later."

    # Placements: no KB data — fallback
    if intent == "placements":
        return (
            "We don't have placement details in our records yet. "
            "You can ask about courses, fees, admissions, scholarships, documents, or contact info."
        )

    # Unknown — suggest topics
    if intent == "unknown":
        return (
            "I can help with courses, fees, admissions, scholarships, documents, and contact info. "
            "What would you like to know?"
        )

    # Greeting
    if intent == "greeting":
        return (
            "Hi! Welcome to CollegeMate — your campus assistant. "
            "Ask me about admissions, fees, courses, scholarships, documents, or contact details."
        )

    # Help
    if intent == "help":
        return (
            "I can tell you about our college info, courses, fees, scholarships, admissions process, "
            "documents required, and contact details. Just ask in your own words!"
        )

    # College info
    if intent == "college_info":
        info = kb.get("college_info", {})
        name = info.get("name", "Bharat Institute of Technology (BIT)")
        short = info.get("short_name", "BIT Meerut")
        typ = info.get("type", "Private")
        aff = info.get("affiliation", "Dr. APJ Abdul Kalam Technical University (AKTU)")
        acc = info.get("accreditation", [])
        acc_str = ", ".join(acc) if acc else "—"
        loc = info.get("location", {})
        addr = loc.get("address", "NH-58, Partapur Bypass, Meerut - 250103")
        city = loc.get("city", "Meerut")
        website = kb.get("official_website", "https://bitmeerut.edu.in/")
        return (
            f"Here's a quick overview:\n\n"
            f"{name} ({short}) — {typ} college\n"
            f"Affiliation: {aff}\n"
            f"Accreditation: {acc_str}\n\n"
            f"Address: {addr}, {city}\n"
            f"Website: {website}"
        )

    # Courses (including "Is B.Tech available?", "Do you have B.Pharm?", etc.)
    if intent == "courses":
        courses = kb.get("courses", [])
        if not courses:
            return "Course details are not available in our records right now."
        msg_lower = message.lower()
        # Map common user wording to course_name substrings for lookup
        course_aliases = (
            ("btech", "b.tech", "bachelor of technology"),
            ("bpharm", "b.pharm", "bachelor of pharmacy"),
            ("dpharm", "d.pharm", "diploma in pharmacy"),
            ("mba", "master of business"),
            ("mca", "master of computer"),
            ("mtech", "m.tech", "master of technology"),
            ("mpharm", "m.pharm", "master of pharmacy"),
        )
        for aliases in course_aliases:
            if any(a in msg_lower for a in aliases):
                # Find the matching course in KB
                for c in courses:
                    name = c.get("course_name", "")
                    if not name:
                        continue
                    name_lower = name.lower()
                    if any(a in name_lower for a in aliases):
                        level = c.get("level", "")
                        duration = c.get("duration", "")
                        elig = c.get("eligibility", "")
                        return (
                            f"Yes! We offer {name}\n"
                            f"Duration: {duration} | Level: {level}\n\n"
                            f"Eligibility: {elig}\n\n"
                            f"Ask about fees if you need the cost!"
                        )
                break
        # No specific course mentioned: return full list
        lines = []
        for c in courses:
            name = c.get("course_name", "")
            level = c.get("level", "")
            duration = c.get("duration", "")
            lines.append(f"• {name} ({level}, {duration})")
        list_str = "\n".join(lines)
        return f"We offer the following programmes:\n{list_str}\n\nAsk about eligibility or fees for any specific course!"

    # Fees (with course-specific detection: "B.Tech fees", "Btech fee", "MBA cost", etc.)
    if intent == "fees":
        fees = kb.get("fees", {})
        tuition = fees.get("tuition_fee", {})
        btech_amt = tuition.get("btech_bpharm")
        pg_amt = tuition.get("mba_mca_mtech_mpharm")
        currency = tuition.get("currency", "INR")
        note = tuition.get("note", "")
        hostel = fees.get("hostel_fee", {})
        hostel_amt = hostel.get("amount")
        hostel_freq = hostel.get("frequency", "per year")
        other = fees.get("other_fees_note", "")
        msg_lower = message.lower()
        # Map user wording to fee tier: UG (B.Tech/B.Pharm/D.Pharm) vs PG (MBA/MCA/M.Tech/M.Pharm)
        ug_keywords = ("btech", "b.tech", "bpharm", "b.pharm", "dpharm", "d.pharm", "bachelor", "undergraduate")
        pg_keywords = ("mba", "mca", "mtech", "m.tech", "mpharm", "m.pharm", "master", "postgraduate", "pg")
        if any(k in msg_lower for k in ug_keywords) and btech_amt is not None:
            course = "B.Tech/B.Pharm"
            if "bpharm" in msg_lower or "b.pharm" in msg_lower:
                course = "B.Pharm"
            elif "btech" in msg_lower or "b.tech" in msg_lower:
                course = "B.Tech"
            elif "dpharm" in msg_lower or "d.pharm" in msg_lower:
                course = "D.Pharm"
            lines = [f"For {course}, tuition is {btech_amt:,} {currency} per year."]
            if note:
                lines.append(note)
            if hostel_amt is not None:
                lines.append(f"Hostel: {hostel_amt:,} {currency} {hostel_freq}.")
            return "Here's the fee information:\n\n" + "\n".join(lines)
        if any(k in msg_lower for k in pg_keywords) and pg_amt is not None:
            course = "MBA/MCA/M.Tech/M.Pharm"
            if "mba" in msg_lower:
                course = "MBA"
            elif "mca" in msg_lower:
                course = "MCA"
            elif "mtech" in msg_lower or "m.tech" in msg_lower:
                course = "M.Tech"
            elif "mpharm" in msg_lower or "m.pharm" in msg_lower:
                course = "M.Pharm"
            lines = [f"For {course}, tuition is {pg_amt:,} {currency} per year."]
            if note:
                lines.append(note)
            if hostel_amt is not None:
                lines.append(f"Hostel: {hostel_amt:,} {currency} {hostel_freq}.")
            return "Here's the fee information:\n\n" + "\n".join(lines)
        # General fee question: full breakdown
        lines = []
        if btech_amt is not None:
            lines.append(f"B.Tech / B.Pharm tuition: {btech_amt:,} {currency} per year")
        if pg_amt is not None:
            lines.append(f"MBA / MCA / M.Tech / M.Pharm tuition: {pg_amt:,} {currency} per year")
        if hostel_amt is not None:
            lines.append(f"Hostel: {hostel_amt:,} {currency} {hostel_freq}")
        if note:
            lines.append(note)
        if other:
            lines.append(other)
        return "Here's the fee information:\n\n" + "\n".join(lines)

    # Scholarships
    if intent == "scholarships":
        sch = kb.get("scholarships", {})
        elig = sch.get("eligibility", "")
        merit = sch.get("merit_scholarships", [])
        girl = sch.get("girl_child_scholarship", {})
        lines = ["Good news — we have scholarships!", "", f"Eligibility: {elig}"]
        if merit:
            lines.append("")
            for m in merit:
                pct = m.get("percentage", "")
                amt = m.get("amount", "")
                lines.append(f"• Merit {pct}: ₹{amt}")
        if girl:
            scheme = girl.get("scheme", "")
            amt = girl.get("amount", "")
            lines.append(f"• Girl child ({scheme}): ₹{amt}")
        return "\n".join(lines)

    # Admissions
    if intent == "admissions":
        adm = kb.get("admissions", {})
        lateral = adm.get("lateral_entry", {})
        direct = adm.get("direct_admission", {})
        anti = adm.get("anti_donation_policy", {})
        lines = ["Here's the admission info:", ""]
        if lateral:
            lines.append("Lateral entry:")
            lines.append("• B.Tech: " + lateral.get("btech", ""))
            lines.append("• B.Pharm: " + lateral.get("bpharm", ""))
            lines.append("")
        if direct:
            lines.append("Direct admission: " + direct.get("quota", ""))
            lines.append("Contact: " + direct.get("contact_email", ""))
            lines.append("")
        if anti:
            lines.append(anti.get("note", ""))
            lines.append("Report concerns: " + anti.get("report_email", ""))
        return "\n".join(lines) if len(lines) > 2 else "Admission details are being updated."

    # Documents required
    if intent == "documents_required":
        doc = kb.get("documents_required", {})
        acad = doc.get("academic", [])
        counsel = doc.get("counseling", [])
        certs = doc.get("certificates", [])
        lines = ["You'll need these documents:", ""]
        if acad:
            lines.append("Academic:")
            for item in acad:
                lines.append("• " + item)
            lines.append("")
        if counsel:
            lines.append("For counseling:")
            for item in counsel:
                lines.append("• " + item)
            lines.append("")
        if certs:
            lines.append("Certificates:")
            for item in certs:
                lines.append("• " + item)
        return "\n".join(lines) if len(lines) > 2 else "Document list is being updated."

    # Contact
    if intent == "contact":
        contact = kb.get("contact_information", {})
        addr = contact.get("address", "")
        phones = contact.get("phone_numbers", [])
        if phones:
            return f"You can reach us at:\n\nAddress: {addr}\n\nPhone:\n" + "\n".join(f"• {p}" for p in phones)
        return f"You can reach us at:\n\nAddress: {addr}"

    return "I can help with courses, fees, admissions, scholarships, documents, and contact info. What would you like to know?"


def maybe_openai_reply(message: str, intent: str, template_reply: str) -> str:
    """If OPENAI_API_KEY is set, optionally use OpenAI to make the reply friendlier from KB context."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key or not KNOWLEDGE_BASE:
        return template_reply
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        # Pass only the relevant KB slice to avoid token waste and keep answers grounded
        kb_slice = {}
        if intent in ("college_info", "courses", "fees", "scholarships", "admissions", "documents_required", "contact"):
            key_map = {
                "college_info": ["college_info", "official_website"],
                "courses": ["courses"],
                "fees": ["fees"],
                "scholarships": ["scholarships"],
                "admissions": ["admissions"],
                "documents_required": ["documents_required"],
                "contact": ["contact_information"],
            }
            keys = key_map.get(intent, [])
            for k in keys:
                if k in KNOWLEDGE_BASE:
                    kb_slice[k] = KNOWLEDGE_BASE[k]
        context = json.dumps(kb_slice, indent=2) if kb_slice else template_reply
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are CollegeMate, a friendly college assistant. Answer ONLY using the provided college data. Be warm, concise, and helpful. Do not invent any information. If the data is given in a list, use it as-is."
                },
                {"role": "user", "content": f"Relevant data:\n{context}\n\nUser asked: {message}\n\nGive a short, friendly reply based only on the data above."}
            ],
            max_tokens=400,
        )
        reply = (response.choices[0].message.content or "").strip()
        return reply if reply else template_reply
    except Exception as e:
        print(f"OpenAI fallback: {e}")
        return template_reply


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return "", 200


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    message = (data.get("message") or "").strip()
    intent = detect_intent(message)
    template_reply = build_reply(intent, message)
    use_openai = os.environ.get("OPENAI_API_KEY")
    reply = maybe_openai_reply(message, intent, template_reply) if use_openai else template_reply
    return jsonify({
        "reply": reply,
        "timestamp": datetime.now().strftime("%H:%M"),
    })


if __name__ == "__main__":
    load_knowledge_base()
    app.run(host="127.0.0.1", port=5000, debug=True)
