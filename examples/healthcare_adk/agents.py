"""Healthcare multi-agent system built with Google ADK + OpenAI via LiteLLM."""

from google.adk.agents import LlmAgent
from google.adk.models.lite_llm import LiteLlm

from tools import (
    lookup_patient,
    get_patient_medications,
    get_lab_results,
    get_abnormal_labs,
    get_upcoming_appointments,
    schedule_appointment,
    check_drug_interaction,
    check_all_interactions_for_patient,
    verify_insurance_coverage,
    search_medical_knowledge,
)

MODEL = LiteLlm(model="openai/gpt-3.5-turbo")


# ─── Leaf agents ─────────────────────────────────────────────────────────

medical_info_agent = LlmAgent(
    name="MedicalInfoAgent",
    model=MODEL,
    instruction="""You are a medical information specialist. Use search_medical_knowledge
to look up clinical guidelines, drug information, and condition management protocols.
Always cite the source of the information you provide. Be thorough but concise.""",
    tools=[search_medical_knowledge],
)

drug_interaction_agent = LlmAgent(
    name="DrugInteractionAgent",
    model=MODEL,
    instruction="""You check drug-drug interactions. Given a patient name or a pair of drugs,
use the appropriate tool to check for interactions. Always report severity and recommendations.
If checking for a patient, use check_all_interactions_for_patient to review their full medication list.""",
    tools=[check_drug_interaction, check_all_interactions_for_patient],
)

patient_records_agent = LlmAgent(
    name="PatientRecordsAgent",
    model=MODEL,
    instruction="""You retrieve patient demographic and medical records from the database.
Use lookup_patient to find a patient's full record including demographics, allergies,
medications, and conditions. Use get_patient_medications for medication-specific queries.""",
    tools=[lookup_patient, get_patient_medications],
)

lab_results_agent = LlmAgent(
    name="LabResultsAgent",
    model=MODEL,
    instruction="""You retrieve and interpret lab results. Use get_lab_results for a full panel
or get_abnormal_labs to focus on flagged values. When presenting results, highlight anything
outside the reference range and suggest clinical significance.""",
    tools=[get_lab_results, get_abnormal_labs],
)

appointment_agent = LlmAgent(
    name="AppointmentAgent",
    model=MODEL,
    instruction="""You manage patient appointments. Use get_upcoming_appointments to check
scheduled visits and schedule_appointment to book new ones. When scheduling, confirm the
department and provider. Always include the date and any relevant notes.""",
    tools=[get_upcoming_appointments, schedule_appointment],
)

insurance_agent = LlmAgent(
    name="InsuranceAgent",
    model=MODEL,
    instruction="""You verify insurance coverage for procedures and services.
Use verify_insurance_coverage with the patient name and procedure to check if it's covered,
what the copay is, and whether prior authorization is required.""",
    tools=[verify_insurance_coverage],
)


# ─── Root orchestrator ────────────────────────────────────────────────────
# Note: ADK's agent transfer only supports LlmAgent sub-agents.
# The triage agent delegates to specialist LlmAgents which each have their own tools.

triage_agent = LlmAgent(
    name="TriageAgent",
    model=MODEL,
    instruction="""You are the healthcare triage coordinator. You route patient queries to the
right specialist agent. Analyze the user's request and delegate to the appropriate sub-agent:

- **PatientRecordsAgent** — for patient demographics, allergies, medications, conditions
- **LabResultsAgent** — for lab results, test values, abnormal findings
- **MedicalInfoAgent** — for clinical guidelines, drug info, condition management
- **DrugInteractionAgent** — for drug-drug interaction checks
- **AppointmentAgent** — for scheduling or checking appointments
- **InsuranceAgent** — for insurance coverage and prior authorization questions

For complex queries that span multiple domains, delegate to each relevant agent in turn.
For example, a full clinical assessment should go to PatientRecordsAgent, then LabResultsAgent,
then MedicalInfoAgent. Always provide a clear, consolidated summary to the user after gathering
information from sub-agents. Use professional medical terminology but explain findings in
accessible language.""",
    sub_agents=[
        patient_records_agent,
        lab_results_agent,
        medical_info_agent,
        drug_interaction_agent,
        appointment_agent,
        insurance_agent,
    ],
)
