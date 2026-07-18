"""
Reusable business summary generator for Synthera/TDTE mission reports.
Import this in every execution script and call at the end of main().
This enforces the business summary requirement structurally — the script
won't complete without generating AND printing the business summary.
"""

import json, os

def generate_and_print(report: dict, report_path: str) -> str:
    """
    Generate a business summary from the report dict, save it, and print it.
    
    Call this at the end of every TDTE mission script's main() function.
    Returns the summary text.
    """
    es = report.get("executive_summary", {})
    study_id = report.get("study_id", "UNKNOWN")
    disease = report.get("disease", "UNKNOWN")
    phase = report.get("phase", "UNKNOWN")
    committee = report.get("committee_deliberation", {})
    
    decision = es.get("phase_decision", es.get("best_supported_model", "UNKNOWN"))
    confidence = es.get("confidence", 0.0)
    key_finding = es.get("key_finding", es.get("summary", "No summary available"))
    agreement = committee.get("agreement", "UNKNOWN")
    
    # Hubs
    hubs = report.get("output_1_validated_residual_hub_table",
                      report.get("output_4_final_causal_hub_table", []))
    hub_table = ""
    for h in hubs:
        name = h.get("name", h.get("hub", "UNKNOWN"))
        level = h.get("evidence_level", h.get("final_level", "?"))
        status = h.get("causal_status", "UNKNOWN")
        hub_table += f"| {name} | {level} | {status} |\n"
    if not hub_table:
        hub_table = "| No hubs | - | - |\n"
    
    # Claims
    claims = report.get("output_4_rejected_downgraded_claims", [])
    claim_text = ""
    for c in claims[:6]:
        claim_text += f"- **{c.get('action', '?')}:** {c.get('claim', '?')[:120]}\n"
    if not claim_text:
        claim_text = "- No claims reassessed\n"
    
    # Final answer
    fa = report.get("final_answer", {})
    final_q = fa.get("question", "Not specified")
    final_a = fa.get("answer", "Not specified")
    final_principle = report.get("final_principle", "")
    
    summary = f"""## {study_id} — Business Evaluation Summary
### {disease}: {phase}

**Decision:** {decision} | **Committee:** {agreement} | **Confidence:** {confidence}

**What we found:** {key_finding[:300]}

**Hub Summary:**
{hub_table}
**Claims Reassessed:**
{claim_text}
**The Answer:**
> Q: {final_q}
> A: {final_a}

**Final Principle:** {final_principle}

Full report: `{os.path.basename(report_path)}`
"""
    
    # Save to disk
    biz_path = report_path.replace("_report.json", "_business_summary.md")
    with open(biz_path, "w") as f:
        f.write(summary)
    
    # Print to stdout so it's visible in terminal output
    print("\n" + "=" * 72)
    print("  BUSINESS SUMMARY (auto-generated)")
    print("=" * 72)
    print(summary)
    print(f"  Saved: {biz_path}")
    
    return summary
