"""
Synthera-2 Design & Scale Module
Visual output layer for non-technical audiences.
Generates HTML infographics, one-pagers, dashboards, and visual reports.
"""

import json, os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class NonTechnicalTranslator:
    """Converts scientific findings into plain-language, metaphor-rich explanations."""
    
    METAPHORS = {
        "vasodilation": "blood vessels widening — like opening a garden hose valve",
        "pde5_inhibition": "preventing the 'off switch' for blood flow from working",
        "ace_inhibition": "blocking the hormone that tightens blood vessels",
        "no_pathway": "making the body's natural vessel-relaxing signal stronger",
        "bp_reduction": "lowering the pressure inside your arteries — like turning down a tap",
        "confidence": "how sure we are, based on how good the evidence is",
        "meta_analysis": "combining results from multiple studies for a clearer picture",
        "rct": "a gold-standard test where people are randomly assigned to treatment or placebo",
        "surrogate_endpoint": "a measurement (like blood pressure) that we hope predicts real outcomes (like preventing heart attacks)",
    }
    
    @classmethod
    def translate(cls, text: str) -> str:
        result = text
        for term, plain in cls.METAPHORS.items():
            result = result.replace(term, plain)
        return result
    
    @classmethod
    def confidence_bar(cls, value: float) -> dict:
        if value >= 0.85:
            return {"label": "STRONG", "color": "#22c55e", "width": f"{int(value*100)}%", "icon": "🟢"}
        elif value >= 0.70:
            return {"label": "GOOD", "color": "#3b82f6", "width": f"{int(value*100)}%", "icon": "🔵"}
        elif value >= 0.50:
            return {"label": "MODERATE", "color": "#f59e0b", "width": f"{int(value*100)}%", "icon": "🟡"}
        elif value >= 0.30:
            return {"label": "EMERGING", "color": "#f97316", "width": f"{int(value*100)}%", "icon": "🟠"}
        else:
            return {"label": "SPECULATIVE", "color": "#ef4444", "width": f"{int(value*100)}%", "icon": "🔴"}


class VisualReportEngine:
    """Generates HTML visual reports from Synthera study JSON."""
    
    CSS = """
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; line-height: 1.6; }
    .container { max-width: 900px; margin: 0 auto; padding: 40px 20px; }
    .hero { background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border: 1px solid #334155; border-radius: 16px; padding: 40px; margin-bottom: 30px; text-align: center; }
    .hero h1 { font-size: 2em; color: #f8fafc; margin-bottom: 10px; }
    .hero .subtitle { color: #94a3b8; font-size: 1.1em; }
    .verdict { display: inline-block; padding: 8px 24px; border-radius: 50px; font-weight: 700; font-size: 1.2em; margin: 15px 0; }
    .verdict.approve { background: #065f46; color: #6ee7b7; border: 1px solid #059669; }
    .verdict.reservations { background: #1e3a5f; color: #93c5fd; border: 1px solid #3b82f6; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 28px; margin-bottom: 20px; }
    .card h2 { color: #f1f5f9; font-size: 1.3em; margin-bottom: 15px; display: flex; align-items: center; gap: 10px; }
    .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin: 15px 0; }
    .metric { background: #0f172a; border-radius: 10px; padding: 18px; text-align: center; border: 1px solid #1e293b; }
    .metric .value { font-size: 2em; font-weight: 800; color: #f8fafc; }
    .metric .label { font-size: 0.85em; color: #64748b; margin-top: 4px; }
    .bar-container { background: #0f172a; border-radius: 8px; height: 28px; margin: 8px 0; overflow: hidden; position: relative; }
    .bar-fill { height: 100%; border-radius: 8px; transition: width 0.5s; display: flex; align-items: center; padding-left: 12px; font-size: 0.85em; font-weight: 600; color: #fff; }
    .mechanism-item { display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #1e293b; }
    .mechanism-item:last-child { border-bottom: none; }
    .mechanism-rank { width: 32px; height: 32px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.9em; flex-shrink: 0; }
    .rank-1 { background: #fbbf24; color: #1e293b; }
    .rank-2 { background: #94a3b8; color: #1e293b; }
    .rank-3 { background: #cd7f32; color: #fff; }
    .rank-4, .rank-5 { background: #475569; color: #94a3b8; }
    .mechanism-info { flex: 1; }
    .mechanism-name { font-weight: 600; color: #e2e8f0; }
    .comparison-table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 0.9em; }
    .comparison-table th { background: #0f172a; color: #64748b; text-align: left; padding: 10px 12px; font-weight: 600; font-size: 0.8em; text-transform: uppercase; letter-spacing: 0.5px; }
    .comparison-table td { padding: 10px 12px; border-bottom: 1px solid #1e293b; }
    .comparison-table tr:last-child td { border-bottom: none; }
    .tag { display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 0.75em; font-weight: 600; margin: 2px; }
    .tag-green { background: #065f46; color: #6ee7b7; }
    .tag-blue { background: #1e3a5f; color: #93c5fd; }
    .tag-yellow { background: #78350f; color: #fcd34d; }
    .tag-red { background: #7f1d1d; color: #fca5a5; }
    .one-liner { background: linear-gradient(135deg, #1e3a5f 0%, #1e293b 100%); border: 1px solid #3b82f6; border-radius: 10px; padding: 20px 24px; margin: 20px 0; font-size: 1.1em; color: #bfdbfe; text-align: center; }
    .decision-box { background: linear-gradient(135deg, #065f46 0%, #064e3b 100%); border: 2px solid #059669; border-radius: 12px; padding: 24px; text-align: center; margin-top: 20px; }
    .decision-box .big-decision { font-size: 1.3em; font-weight: 800; color: #6ee7b7; }
    .advisory { background: #7f1d1d; border: 1px solid #ef4444; border-radius: 10px; padding: 16px 20px; margin: 15px 0; color: #fca5a5; font-weight: 600; }
    .advisory::before { content: '⚠️ '; }
    .footer { text-align: center; color: #475569; font-size: 0.8em; margin-top: 40px; padding-top: 20px; border-top: 1px solid #1e293b; }
    .summary-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 12px 0; }
    .summary-item { background: #0f172a; border-radius: 8px; padding: 14px; }
    .summary-item .q { color: #64748b; font-size: 0.8em; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px; }
    .summary-item .a { color: #e2e8f0; font-weight: 600; }
    @media (max-width: 600px) {
        .container { padding: 20px 12px; }
        .hero { padding: 24px 16px; }
        .hero h1 { font-size: 1.4em; }
        .metric-grid { grid-template-columns: repeat(2, 1fr); }
        .summary-grid { grid-template-columns: 1fr; }
    }
    """
    
    @classmethod
    def from_json(cls, report_path: str) -> str:
        with open(report_path) as f:
            report = json.load(f)
        
        exec_summary = report.get("executive_summary", {})
        mechanisms = report.get("mechanisms_ranked", [])
        primary = report.get("primary_finding", "")
        decision = exec_summary.get("decision", "UNKNOWN")
        verdict_class = "approve" if "APPROVE" in str(decision).upper() and "REJECT" not in str(decision).upper() else "reservations"
        
        conf_raw = exec_summary.get("confidence", "0.7")
        try:
            conf_val = float(str(conf_raw).split("(")[-1].replace(")", "")) if "(" in str(conf_raw) else float(conf_raw)
        except:
            conf_val = 0.7
        
        conf_bar = NonTechnicalTranslator.confidence_bar(conf_val)
        
        metrics_html = ""
        metrics_data = report.get("clinical_outcomes", {}).get("pivotal_trials", [])
        if metrics_data:
            for t in metrics_data[:3]:
                val = t.get("ipss_change", t.get("sbp_change_hibiscus", t.get("key_finding", "")))
                label = t.get("trial", "Trial")[:30]
                if isinstance(val, (int, float)):
                    metrics_html += f'<div class="metric"><div class="value">{val}</div><div class="label">{label}</div></div>'
        
        mech_html = ""
        for i, m in enumerate(mechanisms[:5], 1):
            name = m.get("mechanism", m.get("name", ""))
            mc = m.get("confidence", 0.5)
            mbar = NonTechnicalTranslator.confidence_bar(mc)
            mech_html += f"""
            <div class="mechanism-item">
                <div class="mechanism-rank rank-{i}">{i}</div>
                <div class="mechanism-info">
                    <div class="mechanism-name">{name}</div>
                    <div class="bar-container"><div class="bar-fill" style="width:{mbar['width']};background:{mbar['color']}">{mbar['icon']} {int(mc*100)}%</div></div>
                </div>
            </div>"""
        
        comp_html = ""
        comp_data = report.get("comparative_effectiveness", {}).get("blood_pressure_reduction_comparison", {})
        if not comp_data:
            comp_data = report.get("clinical_evidence", {}).get("comparative_effectiveness", {})
        if comp_data:
            comp_html = '<table class="comparison-table"><tr><th>Treatment</th><th>Effect</th><th>Onset</th><th>Grade</th></tr>'
            for agent, data in list(comp_data.items())[:5]:
                if isinstance(data, dict):
                    sbp = data.get("sbp", data.get("ipss_reduction", data.get("sbp_reduction", "")))
                    onset = data.get("onset", data.get("onset_weeks", ""))
                    grade = data.get("evidence_grade", data.get("quality", ""))
                    comp_html += f'<tr><td><strong>{agent.replace("_", " ").title()}</strong></td><td>{sbp}</td><td>{onset}</td><td>{grade}</td></tr>'
            comp_html += '</table>'
        
        advisory_html = ""
        safety_data = report.get("safety_profile", report.get("safety", {}))
        if safety_data:
            contraindications = safety_data.get("contraindications", [])
            drug_inters = safety_data.get("drug_interactions", [])
            high_risks = [d for d in drug_inters if isinstance(d, dict) and "HIGH" in str(d.get("risk", ""))]
            if contraindications or high_risks:
                advisory_html = '<div class="advisory">'
                if contraindications:
                    advisory_html += "Avoid: " + ", ".join(str(c)[:60] for c in contraindications[:2])
                if high_risks:
                    hi = high_risks[0]
                    advisory_html += f" | Drug interaction: {hi.get('drug_class', hi.get('agent', ''))} — {hi.get('risk', '')} risk"
                advisory_html += '</div>'
        
        summary_items = []
        if report.get("clinical_evidence"):
            ce = report["clinical_evidence"]
            mas = ce.get("meta_analyses", [])
            if mas:
                summary_items.append(("Meta-analysis finding", str(mas[0].get("sbp_reduction", mas[0].get("sbp_change_hibiscus", "")))))
        summary_items.append(("Decision", str(decision)))
        summary_items.append(("Confidence", f"{conf_bar['icon']} {conf_bar['label']} ({int(conf_val*100)}%)"))
        
        summary_html = ""
        for q, a in summary_items[:6]:
            summary_html += f'<div class="summary-item"><div class="q">{q}</div><div class="a">{a}</div></div>'
        
        study_id = report.get("study_id", "STUDY")
        target = report.get("target", "")
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{study_id} — Visual Report</title>
<style>{cls.CSS}</style>
</head>
<body>
<div class="container">
<div class="hero">
    <h1>{target}</h1>
    <div class="subtitle">{study_id} • Synthera-2 • {datetime.now(timezone.utc).strftime('%Y-%m-%d')}</div>
    <div class="verdict {verdict_class}">{decision}</div>
    <div class="bar-container" style="max-width:400px;margin:15px auto 0;">
        <div class="bar-fill" style="width:{conf_bar['width']};background:{conf_bar['color']}">
            {conf_bar['icon']} Confidence: {conf_bar['label']} ({int(conf_val*100)}%)
        </div>
    </div>
</div>
<div class="card">
    <h2>🔬 Key Findings</h2>
    <div class="metric-grid">{metrics_html}</div>
    <div class="one-liner">{primary}</div>
</div>
<div class="card">
    <h2>⚙️ How It Works</h2>
    {mech_html}
</div>
<div class="card">
    <h2>📊 Comparison</h2>
    {comp_html}
</div>
{advisory_html}
<div class="card">
    <h2>📋 At a Glance</h2>
    <div class="summary-grid">{summary_html}</div>
    <div class="decision-box">
        <div class="big-decision">{exec_summary.get('summary', decision)}</div>
    </div>
</div>
<div class="footer">
    Generated by Synthera-2 Design & Scale Engine • Workspace: /data/workspace/Synthera-2<br>
    For detailed data, see full technical report.
</div>
</div>
</body>
</html>"""
        return html
    
    @classmethod
    def save(cls, report_path: str, output_path: str) -> str:
        html = cls.from_json(report_path)
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w") as f:
            f.write(html)
        return output_path


class ExecutiveDashboard:
    """Multi-study dashboard comparing outcomes across missions."""
    
    @classmethod
    def generate(cls, studies: list, output_path: str) -> str:
        cards_html = ""
        for i, s in enumerate(studies):
            decision = s.get("decision", "")
            conf = s.get("confidence", 0.7)
            conf_bar = NonTechnicalTranslator.confidence_bar(conf)
            verdict_class = "approve" if "APPROVE" in str(decision).upper() and "REJECT" not in str(decision).upper() else "reservations"
            
            tags_html = ""
            for tag in s.get("tags", [])[:3]:
                colors = ["tag-green", "tag-blue", "tag-yellow", "tag-red"]
                tags_html += f'<span class="tag {colors[i % len(colors)]}">{tag}</span>'
            
            cards_html += f"""
            <div class="card">
                <h2>#{i+1} {s.get('title', 'Study')}</h2>
                <div class="verdict {verdict_class}" style="font-size:0.9em;padding:4px 16px;">{decision}</div>
                <div style="margin:8px 0;">{tags_html}</div>
                <p style="color:#94a3b8;font-size:0.9em;margin:10px 0;">{s.get('one_liner', '')[:150]}...</p>
                <div class="bar-container"><div class="bar-fill" style="width:{conf_bar['width']};background:{conf_bar['color']}">{conf_bar['icon']} {int(conf*100)}%</div></div>
            </div>"""
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Synthera-2 Executive Dashboard</title>
<style>{VisualReportEngine.CSS}
    .dashboard-header {{ text-align: center; padding: 30px; }}
    .dashboard-header h1 {{ color: #fbbf24; font-size: 2em; }}
    .study-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 20px; }}
</style>
</head>
<body>
<div class="container">
<div class="dashboard-header">
    <h1>🧬 Synthera-2 Executive Dashboard</h1>
    <p style="color:#64748b;">{len(studies)} studies • {datetime.now(timezone.utc).strftime('%Y-%m-%d')}</p>
</div>
<div class="study-grid">{cards_html}</div>
<div class="footer">Synthera-2 Design & Scale Engine • /data/workspace/Synthera-2</div>
</div>
</body>
</html>"""
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w") as f:
            f.write(html)
        return output_path


def generate_all_visuals():
    """Generate visual reports for all completed Synthera-2 studies."""
    studies = [
        {
            "path": ".hermes/real_study_tad001_report.json",
            "output": ".hermes/visual_tad001_tadalafil_preworkout.html",
            "title": "Tadalafil 5mg Pre-Workout",
            "decision": "APPROVE_WITH_RESERVATIONS",
            "confidence": 0.62,
            "tags": ["tadalafil", "bodybuilding", "vasodilation"],
            "one_liner": "The pump is real. Performance gains are not. Nitrate interaction is dangerous.",
        },
        {
            "path": ".hermes/real_study_tad002_report.json",
            "output": ".hermes/visual_tad002_tadalafil_bph.html",
            "title": "Tadalafil 5mg x 3 Months for BPH",
            "decision": "APPROVE",
            "confidence": 0.89,
            "tags": ["tadalafil", "bph", "dual-indication"],
            "one_liner": "The best first-line BPH drug for men with ED. No sexual side effects. Rapid onset.",
        },
        {
            "path": ".hermes/real_study_nat003_report.json",
            "output": ".hermes/visual_nat003_hibiscus_bp.html",
            "title": "Hibiscus Tea & Blood Pressure",
            "decision": "APPROVE_WITH_RESERVATIONS",
            "confidence": 0.72,
            "tags": ["hibiscus", "hypertension", "natural-therapeutic"],
            "one_liner": "Multi-mechanism natural antihypertensive. SBP -7.6 mmHg. Best for mild/pre-HT.",
        },
    ]
    
    results = []
    for s in studies:
        try:
            out = VisualReportEngine.save(s["path"], s["output"])
            print(f"  OK {s['title']}: {out}")
            results.append(out)
        except Exception as e:
            print(f"  FAIL {s['title']}: {e}")
    
    dashboard_path = ".hermes/visual_dashboard.html"
    try:
        ExecutiveDashboard.generate(studies, dashboard_path)
        print(f"  OK Dashboard: {dashboard_path}")
        results.append(dashboard_path)
    except Exception as e:
        print(f"  FAIL Dashboard: {e}")
    
    return results


if __name__ == "__main__":
    print("=" * 60)
    print("  Synthera-2 Design & Scale Engine")
    print("=" * 60)
    generate_all_visuals()
    print("\nDone.")
