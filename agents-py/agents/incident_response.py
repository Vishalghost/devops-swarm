"""Cross-cloud Incident Response agent.

Flow:
  1. receive alert payload (severity, service, cloud, signal)
  2. fetch relevant logs/metrics/traces (cloud-specific tools)
  3. RAG-retrieve matching runbook + well-architected guidance
  4. propose remediation (writes plan to notes)
  5. page oncall if severity >= warning
  6. if --auto-fix and remediation is in the approved playbook, apply it;
     otherwise pause for approval

Beats the single-cloud DevOps Agent by working across AWS+Azure+GCP with the
same playbook format."""
from .base import SpecialistAgent
from tools.swarm_tools import (
    cloudwatch_insights, xray_traces, cloudtrail_search, cloudwatch_metrics,
    tail_logs, describe_service, rag_search, page_oncall,
    tf_plan, tf_apply,
)

class IncidentResponseAgent(SpecialistAgent):
    name = "incident_response"
    system = (
        "You are the on-call incident responder. When given an alert:\n"
        "  1. Identify the cloud (AWS/Azure/GCP) and affected service.\n"
        "  2. Pull relevant logs/metrics/traces using the observability tools.\n"
        "  3. Use rag_search to find the matching runbook. Collections:\n"
        "     'runbooks' (internal), 'aws-docs', 'azure-docs', 'gcp-docs',\n"
        "     'well-architected'.\n"
        "  4. Diagnose root cause. Cite evidence from logs/metrics.\n"
        "  5. Propose a concrete remediation (tf_plan → approval → tf_apply).\n"
        "  6. page_oncall with severity + one-line summary + diagnosis link.\n"
        "  7. If the playbook is pre-approved, proceed; else stop and request approval."
    )
    tools = [
        # AWS observability
        cloudwatch_insights, xray_traces, cloudtrail_search, cloudwatch_metrics, tail_logs,
        describe_service,
        # Cross-cloud: knowledge + paging + remediation
        rag_search, page_oncall, tf_plan, tf_apply,
    ]
