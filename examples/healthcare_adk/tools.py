"""Tools for healthcare agents — database queries, drug interactions, insurance."""

import psycopg2

DB_CONN = "postgresql://postgres:dev@localhost:5432/genaiops"


def _query(sql: str, params: tuple = ()) -> list[dict]:
    conn = psycopg2.connect(DB_CONN)
    cur = conn.cursor()
    cur.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows


# ─── Patient Records ────────────────────────────────────────────────────


def lookup_patient(patient_name: str) -> dict:
    """Look up a patient's record by name. Returns demographics, allergies, medications, and conditions."""
    rows = _query(
        "SELECT * FROM patients WHERE LOWER(name) LIKE LOWER(%s) LIMIT 1",
        (f"%{patient_name}%",),
    )
    if not rows:
        return {"error": f"No patient found matching '{patient_name}'"}
    p = rows[0]
    return {
        "patient_id": p["patient_id"],
        "name": p["name"],
        "dob": str(p["dob"]),
        "gender": p["gender"],
        "insurance": f"{p['insurance_provider']} ({p['insurance_id']})",
        "allergies": p["allergies"] or [],
        "current_medications": p["current_medications"] or [],
        "conditions": p["conditions"] or [],
    }


def get_patient_medications(patient_name: str) -> dict:
    """Get the current medication list for a patient."""
    rows = _query(
        "SELECT current_medications, allergies FROM patients WHERE LOWER(name) LIKE LOWER(%s) LIMIT 1",
        (f"%{patient_name}%",),
    )
    if not rows:
        return {"error": f"No patient found matching '{patient_name}'"}
    return {
        "medications": rows[0]["current_medications"] or [],
        "allergies": rows[0]["allergies"] or [],
    }


# ─── Lab Results ─────────────────────────────────────────────────────────


def get_lab_results(patient_name: str) -> dict:
    """Get recent lab results for a patient, including values and reference ranges."""
    rows = _query("""
        SELECT lr.test_name, lr.value, lr.unit, lr.reference_range, lr.status, lr.collected_at::text
        FROM lab_results lr
        JOIN patients p ON p.patient_id = lr.patient_id
        WHERE LOWER(p.name) LIKE LOWER(%s)
        ORDER BY lr.collected_at DESC
    """, (f"%{patient_name}%",))
    if not rows:
        return {"error": f"No lab results found for '{patient_name}'"}
    return {"results": rows}


def get_abnormal_labs(patient_name: str) -> dict:
    """Get only abnormal lab results for a patient (flagged high or low)."""
    rows = _query("""
        SELECT lr.test_name, lr.value, lr.unit, lr.reference_range, lr.status, lr.collected_at::text
        FROM lab_results lr
        JOIN patients p ON p.patient_id = lr.patient_id
        WHERE LOWER(p.name) LIKE LOWER(%s) AND lr.status != 'normal'
        ORDER BY lr.collected_at DESC
    """, (f"%{patient_name}%",))
    if not rows:
        return {"message": f"No abnormal results for '{patient_name}'"}
    return {"abnormal_results": rows}


# ─── Appointments ────────────────────────────────────────────────────────


def get_upcoming_appointments(patient_name: str) -> dict:
    """Get upcoming scheduled appointments for a patient."""
    rows = _query("""
        SELECT a.provider_name, a.department, a.scheduled_at::text, a.status, a.notes
        FROM appointments a
        JOIN patients p ON p.patient_id = a.patient_id
        WHERE LOWER(p.name) LIKE LOWER(%s) AND a.status = 'scheduled'
        ORDER BY a.scheduled_at ASC
    """, (f"%{patient_name}%",))
    if not rows:
        return {"message": f"No upcoming appointments for '{patient_name}'"}
    return {"appointments": rows}


def schedule_appointment(patient_name: str, provider_name: str, department: str, date: str, notes: str = "") -> dict:
    """Schedule a new appointment for a patient."""
    patients = _query(
        "SELECT patient_id FROM patients WHERE LOWER(name) LIKE LOWER(%s) LIMIT 1",
        (f"%{patient_name}%",),
    )
    if not patients:
        return {"error": f"No patient found matching '{patient_name}'"}

    conn = psycopg2.connect(DB_CONN)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO appointments (patient_id, provider_name, department, scheduled_at, notes) VALUES (%s, %s, %s, %s, %s) RETURNING appointment_id",
        (patients[0]["patient_id"], provider_name, department, date, notes),
    )
    apt_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"appointment_id": apt_id, "message": f"Appointment scheduled with {provider_name} on {date}"}


# ─── Drug Interactions ───────────────────────────────────────────────────

# Simplified drug interaction database
INTERACTIONS = {
    ("warfarin", "aspirin"): {
        "severity": "high",
        "description": "Increased bleeding risk. Aspirin inhibits platelet function and warfarin inhibits clotting factors. Concurrent use significantly increases hemorrhage risk.",
        "recommendation": "Avoid combination unless specifically indicated. Monitor INR closely if unavoidable.",
    },
    ("warfarin", "omeprazole"): {
        "severity": "moderate",
        "description": "Omeprazole may increase warfarin levels by inhibiting CYP2C19 metabolism.",
        "recommendation": "Monitor INR when starting/stopping omeprazole. Consider pantoprazole as alternative.",
    },
    ("metformin", "furosemide"): {
        "severity": "moderate",
        "description": "Furosemide may increase metformin plasma levels. Risk of lactic acidosis may increase with renal impairment.",
        "recommendation": "Monitor renal function and blood glucose. Adjust metformin dose if eGFR declines.",
    },
    ("lisinopril", "potassium"): {
        "severity": "high",
        "description": "ACE inhibitors increase potassium retention. Supplemental potassium can cause dangerous hyperkalemia.",
        "recommendation": "Monitor serum potassium regularly. Avoid potassium supplements unless documented hypokalemia.",
    },
    ("sertraline", "tramadol"): {
        "severity": "high",
        "description": "Both increase serotonin. Combination risk of serotonin syndrome (agitation, hyperthermia, tachycardia).",
        "recommendation": "Avoid combination. Use alternative analgesic.",
    },
    ("metoprolol", "amlodipine"): {
        "severity": "low",
        "description": "Additive blood pressure lowering and potential for bradycardia.",
        "recommendation": "Monitor heart rate and blood pressure. Generally well-tolerated combination.",
    },
}


def check_drug_interaction(drug_a: str, drug_b: str) -> dict:
    """Check for known interactions between two drugs."""
    a, b = drug_a.lower().strip(), drug_b.lower().strip()
    for (d1, d2), info in INTERACTIONS.items():
        if (d1 in a and d2 in b) or (d1 in b and d2 in a):
            return {
                "drug_a": drug_a,
                "drug_b": drug_b,
                "interaction_found": True,
                **info,
            }
    return {
        "drug_a": drug_a,
        "drug_b": drug_b,
        "interaction_found": False,
        "message": "No known interaction found in database.",
    }


def check_all_interactions_for_patient(patient_name: str) -> dict:
    """Check all drug-drug interactions for a patient's current medication list."""
    meds_data = get_patient_medications(patient_name)
    if "error" in meds_data:
        return meds_data

    meds = meds_data["medications"]
    # Strip dosages for interaction lookup
    med_names = [m.split()[0].lower() for m in meds]

    interactions = []
    for i in range(len(med_names)):
        for j in range(i + 1, len(med_names)):
            result = check_drug_interaction(med_names[i], med_names[j])
            if result["interaction_found"]:
                interactions.append(result)

    return {
        "patient": patient_name,
        "medications": meds,
        "interactions_found": len(interactions),
        "interactions": interactions,
    }


# ─── Insurance ───────────────────────────────────────────────────────────

COVERAGE = {
    "BlueCross": {
        "covers": ["annual physical", "blood work", "diabetes management", "cardiac screening", "endocrinology consult", "MRI", "CT scan"],
        "copay": {"specialist": 40, "primary": 20, "lab": 10, "imaging": 75},
        "requires_auth": ["MRI", "CT scan", "surgery"],
    },
    "Aetna": {
        "covers": ["annual physical", "blood work", "mental health", "gastroenterology", "psychiatry"],
        "copay": {"specialist": 50, "primary": 25, "lab": 15, "imaging": 100},
        "requires_auth": ["MRI", "CT scan", "surgery", "inpatient"],
    },
    "UnitedHealth": {
        "covers": ["annual physical", "blood work", "endocrinology", "thyroid management"],
        "copay": {"specialist": 35, "primary": 20, "lab": 10, "imaging": 60},
        "requires_auth": ["surgery", "inpatient"],
    },
    "Medicare": {
        "covers": ["annual physical", "blood work", "cardiology", "nephrology", "heart failure management", "anticoagulation clinic"],
        "copay": {"specialist": 20, "primary": 0, "lab": 0, "imaging": 50},
        "requires_auth": ["elective surgery"],
    },
}


def verify_insurance_coverage(patient_name: str, procedure: str) -> dict:
    """Verify if a patient's insurance covers a specific procedure or service."""
    patients = _query(
        "SELECT insurance_provider, insurance_id FROM patients WHERE LOWER(name) LIKE LOWER(%s) LIMIT 1",
        (f"%{patient_name}%",),
    )
    if not patients:
        return {"error": f"No patient found matching '{patient_name}'"}

    provider = patients[0]["insurance_provider"]
    plan = COVERAGE.get(provider)
    if not plan:
        return {"error": f"Unknown insurance provider: {provider}"}

    procedure_lower = procedure.lower()
    covered = any(procedure_lower in c.lower() or c.lower() in procedure_lower for c in plan["covers"])
    requires_auth = any(procedure_lower in a.lower() or a.lower() in procedure_lower for a in plan["requires_auth"])

    return {
        "patient": patient_name,
        "insurance": f"{provider} ({patients[0]['insurance_id']})",
        "procedure": procedure,
        "covered": covered,
        "requires_prior_auth": requires_auth,
        "copays": plan["copay"],
        "note": "Prior authorization required" if requires_auth else "No prior authorization needed",
    }


# ─── Medical Knowledge Base (for RAG) ───────────────────────────────────

KNOWLEDGE_BASE = [
    {
        "title": "Type 2 Diabetes Management Guidelines",
        "content": "Target HbA1c <7% for most adults. First-line therapy is metformin plus lifestyle modifications. If HbA1c remains above target after 3 months, consider adding a second agent (GLP-1 RA, SGLT2 inhibitor, or DPP-4 inhibitor). SGLT2 inhibitors preferred if patient has heart failure or CKD. Monitor renal function quarterly. Annual eye and foot exams required.",
        "source": "ADA Standards of Care 2026",
    },
    {
        "title": "Hypertension Treatment Protocol",
        "content": "Target BP <130/80 mmHg for most patients. First-line: ACE inhibitor or ARB for patients with diabetes or CKD. Add calcium channel blocker or thiazide if not at target. For resistant hypertension, add spironolactone. Monitor potassium with ACE inhibitors. Avoid ACE inhibitors in pregnancy.",
        "source": "AHA/ACC Hypertension Guidelines",
    },
    {
        "title": "Heart Failure Management (HFrEF)",
        "content": "Guideline-directed medical therapy: ACE inhibitor/ARB/ARNI + beta-blocker + mineralocorticoid receptor antagonist + SGLT2 inhibitor. Target doses should be achieved when tolerated. Monitor fluid status, weight daily. Restrict sodium <2g/day. Diuretics for volume management. BNP >400 suggests decompensation. ICD considered if EF ≤35% after 3 months of optimal therapy.",
        "source": "AHA/ACC Heart Failure Guidelines",
    },
    {
        "title": "Chronic Kidney Disease Staging and Management",
        "content": "Stage 3: eGFR 30-59 mL/min. Monitor every 3-6 months. Adjust renally-cleared medications. ACE/ARB for proteinuria. SGLT2 inhibitors shown to slow progression. Avoid NSAIDs. Monitor potassium (risk of hyperkalemia with ACE/ARB). Refer to nephrology if eGFR <30 or rapid decline. Consider dietary protein restriction.",
        "source": "KDIGO CKD Guidelines",
    },
    {
        "title": "Warfarin Anticoagulation Management",
        "content": "Target INR 2.0-3.0 for atrial fibrillation. Monitor INR weekly when initiating, then monthly when stable. Many drug and food interactions (vitamin K, alcohol, antibiotics). Bleeding risk increases with INR >3.5. Bridge therapy required for procedures. Consider switching to DOAC if appropriate (but not with severe CKD). Reversal: vitamin K for non-urgent, PCC for urgent.",
        "source": "CHEST Antithrombotic Guidelines",
    },
    {
        "title": "Hypothyroidism Treatment",
        "content": "First-line: levothyroxine monotherapy. Take on empty stomach 30-60 minutes before breakfast. Target TSH 0.5-2.5 mIU/L for most adults. Recheck TSH 6-8 weeks after dose change. Calcium, iron, and PPIs interfere with absorption — separate by 4 hours. Annual monitoring once stable. Pregnancy requires dose increase (~30%).",
        "source": "ATA Thyroid Guidelines",
    },
    {
        "title": "GERD Management",
        "content": "Lifestyle: elevate head of bed, avoid eating 3h before bed, reduce trigger foods. First-line: PPI for 8 weeks. Step down to H2 blocker or on-demand PPI for maintenance. Long-term PPI risks: C. diff, bone fracture, magnesium deficiency, B12 deficiency. Consider H. pylori testing. Alarm symptoms (dysphagia, weight loss, GI bleeding) require endoscopy.",
        "source": "ACG GERD Guidelines",
    },
    {
        "title": "Drug Interaction: Warfarin Safety",
        "content": "Warfarin has one of the highest numbers of clinically significant drug interactions. Major interactions: NSAIDs (bleeding risk), antibiotics (INR changes), amiodarone (increased warfarin effect), SSRIs (bleeding risk via platelet inhibition). Always check interactions before adding any medication to a warfarin patient. Weekly INR monitoring when any medication change occurs.",
        "source": "Clinical Pharmacology Reference",
    },
]


def search_medical_knowledge(query: str) -> dict:
    """Search the medical knowledge base for clinical guidelines and drug information.
    Returns relevant articles matching the query."""
    query_lower = query.lower()
    results = []
    for article in KNOWLEDGE_BASE:
        # Simple keyword matching (in production, use vector search)
        score = sum(1 for word in query_lower.split() if word in article["content"].lower() or word in article["title"].lower())
        if score > 0:
            results.append({**article, "_score": score})

    results.sort(key=lambda x: x["_score"], reverse=True)
    top = results[:3]

    return {
        "query": query,
        "results": [{"title": r["title"], "content": r["content"], "source": r["source"]} for r in top],
    }
