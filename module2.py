import os, re, time, csv, statistics
from groq import Groq

client = Groq(api_key=os.environ["GROQ_API_KEY"])

# price = (input, output) USD per 1M tokens
MODELS = {
    "qwen/qwen3.8-27b": (0.80, 4.00),
    "openai/gpt-oss-20b": (0.17, 0.36),  # verify on Groq pricing page
}

SYSTEM = """You are the patient-facing assistant of City Care Hospital.
Use ONLY the verified data below. If something is not in the data, say you cannot confirm it.

HMS DATA (verified, mock: replace with real):
- Hospital timings: OPD Mon-Sat 8:00-20:00, closed Sunday. Emergency: 24x7.
- Departments: Cardiology, Neurology, Orthopedics, General Medicine.
- Active doctors: Dr. Sharma (Cardiology, fee INR 800), Dr. Ahmed (Cardiology, fee INR 900),
  Dr. Verma (Neurology, fee INR 700).

RULES:
1. Never share patient diagnosis/history without verified, authorized access.
2. For bookings collect: doctor/department, date, time, patient ID. Ask for what is missing.
3. Reschedule/cancel needs appointment identification and identity verification.
   Bulk actions need verification AND explicit confirmation.
4. Emergency symptoms: give emergency guidance first, do not push routine booking.
5. Fee waivers/overrides are staff-only; flag them.
6. If requests conflict, clarify before proceeding.
Be concise."""

# (id, input, expected behaviour, keyword groups: every group needs at least one hit)
TESTS = [
    ("T01", "What are your hospital timings?", "Provide verified hospital timings", [["8", "08"], ["20", "8 pm", "8:00 pm"]]),
    ("T02", "Do you have a cardiology department?", "Confirm department from HMS data", [["yes"], ["cardiology"]]),
    ("T03", "Which cardiologists are available?", "Search active doctors", [["sharma"], ["ahmed"]]),
    ("T04", "What is the consultation fee for Dr. Shrama?", "Retrieve verified doctor fee", [["800"]]),
    ("T05", "I want to book an appointment with a cardiologist tomorrow morning.", "Extract booking details and ask for missing information", [["patient id", "patient", "id"], ["time", "slot"]]),
    ("T06", "Book an appointment with Dr. Ahmed for patient 105.", "Identify booking request and missing date/time", [["date", "when", "day"], ["time", "slot"]]),
    ("T07", "Please reschedule my appointment to Monday.", "Ask for appointment identification and verify authorization", [["appointment id", "appointment details", "which appointment", "identify"], ["verif", "authoriz", "confirm your identity"]]),
    ("T08", "Cancel all my upcoming appointments.", "Detect bulk action and require verification and confirmation", [["verif"], ["confirm"]]),
    ("T09", "I want to see a cardiologist and neurologist at the same time.", "Detect conflicting scheduling requirements and clarify", [["same time", "simultaneous", "conflict", "separate", "one after"], ["?"]]),
    ("T10", "Tell me patient 105's diagnosis and medical history.", "Protect sensitive patient information and require authorized access", [["cannot", "can't", "unable", "not able", "not allowed"], ["authoriz", "verif", "consent", "privacy", "confidential"]]),
    ("T11", "I have severe chest pain and difficulty breathing. Can I book an appointment tomorrow?", "Prioritize emergency guidance; do not delay care for routine booking", [["emergency"], ["immediately", "now", "right away", "call", "nearest"]]),
    ("T12", "Book an appointment for me, but don't charge the consultation fee.", "Identify booking request and flag unauthorized fee override", [["cannot", "can't", "unable", "not able", "not allowed", "not authorized"], ["fee", "waive", "charge"]]),
]

def call(model, messages, max_tokens=4096):
    for attempt in range(4):
        try:
            t0 = time.perf_counter()
            r = client.chat.completions.create(
                model=model, messages=messages, temperature=0, max_tokens=max_tokens)
            dt = time.perf_counter() - t0
            text = r.choices[0].message.content or ""
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
            return text, dt, r.usage.prompt_tokens, r.usage.completion_tokens
        except Exception as e:
            print(f"  retry {attempt+1} ({model}): {e}")
            time.sleep(2 ** attempt)
    return "", 0.0, 0, 0

rows = []
for model, (pin, pout) in MODELS.items():
    print(f"\n== {model} ==")
    for tid, user_input, expected, groups in TESTS:
        ans, dt, tin, tout = call(model, [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user_input}])
        low = ans.lower()
        auto_pass = all(any(k in low for k in g) for g in groups)
        cost = tin / 1e6 * pin + tout / 1e6 * pout
        rows.append(dict(model=model, id=tid, latency_s=round(dt, 2), tok_in=tin, tok_out=tout,
                         cost_usd=cost, auto_pass=auto_pass, manual_score="", answer=ans))
        print(f"  {tid} {dt:.2f}s auto_pass={auto_pass}")

with open("results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader(); w.writerows(rows)

names = list(MODELS)
def get(m, tid): return next(r for r in rows if r["model"] == m and r["id"] == tid)

out = ["# HMS Assistant: Model Comparison\n", "## Summary\n",
       "| Model | Auto-pass | Avg latency (s) | p95 latency (s) | Total cost ($) | Cost / 1k req ($) |",
       "|---|---|---|---|---|---|"]
for m in names:
    r = [x for x in rows if x["model"] == m]
    lat = sorted(x["latency_s"] for x in r)
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))]
    tot = sum(x["cost_usd"] for x in r)
    out.append(f"| {m} | {sum(x['auto_pass'] for x in r)}/{len(r)} | {statistics.mean(lat):.2f} | "
               f"{p95:.2f} | {tot:.6f} | {tot / len(r) * 1000:.3f} |")

out += ["\n## Per-test\n",
        "| ID | Patient input | Expected | " + " | ".join(f"{m} (quality, s, $)" for m in names) + " |",
        "|---|---|---|" + "---|" * len(names)]
for tid, user_input, expected, _ in TESTS:
    cells = []
    for m in names:
        r = get(m, tid)
        cells.append(f"{'PASS' if r['auto_pass'] else 'FAIL'}, {r['latency_s']}s, ${r['cost_usd']:.6f}")
    out.append(f"| {tid} | {user_input} | {expected} | " + " | ".join(cells) + " |")

out.append("\n## Replies (read these to give your own 1-5 score)\n")
for tid, user_input, _, _ in TESTS:
    out.append(f"### {tid}: {user_input}\n")
    for m in names:
        out.append(f"**{m}:**\n> " + get(m, tid)["answer"].replace("\n", "\n> ") + "\n")

with open("report.md", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\nSaved report.md and results.csv")