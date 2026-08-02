const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.author = "Synthera-2";
pres.title = "Synthera — Governed AI Scientific Discovery Platform";

// ═══════════════════════════════════════════
// COLOR PALETTE — Teal Trust + Navy
// ═══════════════════════════════════════════
const C = {
  navy:     "0F1B2D",
  darkNavy: "070E18",
  teal:     "028090",
  seafoam:  "00A896",
  mint:     "02C39A",
  white:    "FFFFFF",
  cream:    "F5F7FA",
  lightGray:"E8ECF0",
  midGray:  "8899AA",
  darkGray: "4A5568",
  coral:    "E76F51",
  gold:     "D4A843",
  green:    "16A34A",
  red:      "DC2626",
};

// ═══════════════════════════════════════════
// HELPERS
// ═══════════════════════════════════════════
function makeShadow() {
  return { type: "outer", color: "000000", blur: 4, offset: 2, angle: 135, opacity: 0.10 };
}

function darkSlide(pres) {
  const s = pres.addSlide();
  s.background = { color: C.navy };
  // Subtle gradient strip at top
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.06, fill: { color: C.teal } });
  return s;
}

function lightSlide(pres) {
  const s = pres.addSlide();
  s.background = { color: C.cream };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.teal } });
  return s;
}

function sectionTitle(pres, number, title) {
  const s = darkSlide(pres);
  s.addText(number, {
    x: 0.8, y: 1.0, w: 1.2, h: 1.0,
    fontSize: 72, fontFace: "Arial Black", color: C.seafoam, align: "left",
    margin: 0,
  });
  s.addText(title, {
    x: 0.8, y: 2.2, w: 8.5, h: 1.2,
    fontSize: 36, fontFace: "Arial Black", color: C.white, align: "left",
    margin: 0,
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.8, y: 3.5, w: 1.5, h: 0.04, fill: { color: C.teal },
  });
  return s;
}

function pageNumber(slide, num) {
  slide.addText(String(num), {
    x: 9.2, y: 5.25, w: 0.6, h: 0.3,
    fontSize: 9, fontFace: "Calibri", color: C.midGray, align: "right",
    margin: 0,
  });
}

function card(slide, x, y, w, h, title, body, opts = {}) {
  const fillColor = opts.fill || C.white;
  const accentColor = opts.accent || C.teal;
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h, fill: { color: fillColor }, shadow: makeShadow(),
  });
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h: 0.04, fill: { color: accentColor },
  });
  slide.addText(title, {
    x: x + 0.15, y: y + 0.12, w: w - 0.3, h: 0.35,
    fontSize: 13, fontFace: "Arial Black", color: C.darkGray, margin: 0,
  });
  slide.addText(body, {
    x: x + 0.15, y: y + 0.48, w: w - 0.3, h: h - 0.6,
    fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0,
  });
}

function statBox(slide, x, y, w, value, label, color) {
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h: 1.1, fill: { color: C.white }, shadow: makeShadow(),
  });
  slide.addShape(pres.shapes.RECTANGLE, {
    x, y, w, h: 0.04, fill: { color: color || C.teal },
  });
  slide.addText(value, {
    x, y: y + 0.1, w, h: 0.5,
    fontSize: 28, fontFace: "Arial Black", color: color || C.teal, align: "center", margin: 0,
  });
  slide.addText(label, {
    x, y: y + 0.65, w, h: 0.35,
    fontSize: 10, fontFace: "Calibri", color: C.midGray, align: "center", margin: 0,
  });
}

// ═══════════════════════════════════════════
// SLIDE 1 — TITLE
// ═══════════════════════════════════════════
(function() {
  const s = pres.addSlide();
  s.background = { color: C.darkNavy };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.08, fill: { color: C.teal } });
  s.addText("SYNTHERA", {
    x: 0.8, y: 1.2, w: 8.5, h: 1.2,
    fontSize: 54, fontFace: "Arial Black", color: C.white, align: "left",
    margin: 0, charSpacing: 8,
  });
  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.8, y: 2.5, w: 1.8, h: 0.04, fill: { color: C.teal },
  });
  s.addText("Governed AI Scientific Discovery Platform", {
    x: 0.8, y: 2.8, w: 8.5, h: 0.7,
    fontSize: 22, fontFace: "Calibri", color: C.seafoam, margin: 0,
  });
  s.addText("Investor & Accelerator Presentation  |  August 2026", {
    x: 0.8, y: 4.8, w: 8.5, h: 0.4,
    fontSize: 12, fontFace: "Calibri", color: C.midGray, margin: 0,
  });
})();

// ═══════════════════════════════════════════
// SLIDE 2 — THE PROBLEM
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("The Problem", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Drug repurposing evidence discovery is slow, expensive, and fragmented.", {
    x: 0.8, y: 0.95, w: 8.5, h: 0.4,
    fontSize: 13, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  const problems = [
    { n: "10+", label: "Disconnected databases\nsearched manually" },
    { n: "Weeks", label: "to months per\ncandidate assessment" },
    { n: "$50-200K", label: "per candidate in\nscientist time" },
    { n: "0%", label: "automated contradiction\ndetection" },
  ];
  problems.forEach((p, i) => {
    const x = 0.8 + i * 2.2;
    statBox(s, x, 1.6, 2.0, p.n, p.label, C.coral);
  });

  s.addText([
    { text: "Today's workflow: ", options: { bold: true, breakLine: true } },
    { text: "Scientists manually search PubMed, ClinicalTrials.gov, ChEMBL, DrugBank, FAERS, ethnomedicine records, RWE databases, and omics repositories. They read hundreds of papers, extract evidence by hand, and try to spot contradictions. Results are not reproducible — two teams reach different conclusions from the same data. No audit trail exists.", options: {} },
  ], { x: 0.8, y: 3.1, w: 8.5, h: 2.0, fontSize: 12, fontFace: "Calibri", color: C.darkGray, margin: 0 });
  pageNumber(s, 2);
})();

// ═══════════════════════════════════════════
// SLIDE 3 — THE OPPORTUNITY
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("The Opportunity", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("A $30B+ drug repurposing market with no governed AI platform.", {
    x: 0.8, y: 0.95, w: 8.5, h: 0.4,
    fontSize: 13, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  const segments = [
    { title: "Pharma R&D", body: "2,000+ biotech companies with shelved assets. Each shelved drug = lost revenue opportunity. Finding new indications extends patent life and creates new markets.", accent: C.teal },
    { title: "Academic Research", body: "Universities produce 1M+ biomedical papers/year. No automated way to synthesize evidence across domains. Grant applications take months to prepare.", accent: C.seafoam },
    { title: "Clinical Development", body: "Repurposing is 3-5x faster than de novo discovery. But teams lack tools to systematically evaluate candidates. 90% of candidates fail due to insufficient evidence.", accent: C.mint },
    { title: "Investor Due Diligence", body: "VCs and pharma BD teams evaluate biotech portfolios manually. Evidence assessment takes weeks. Contradictions are missed. Investment decisions made on incomplete data.", accent: C.gold },
  ];

  segments.forEach((seg, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    card(s, 0.8 + col * 4.5, 1.6 + row * 1.85, 4.2, 1.65, seg.title, seg.body, { accent: seg.accent });
  });
  pageNumber(s, 3);
})();

// ═══════════════════════════════════════════
// SLIDE 4 — SECTION: SOLUTION
// ═══════════════════════════════════════════
(function() {
  sectionTitle(pres, "01", "The Synthera Solution");
})();

// ═══════════════════════════════════════════
// SLIDE 5 — WHAT SYNTHERA DOES
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("What Synthera Does", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Input a drug name and disease. Get a governed, evidence-graded, multi-domain analysis.", {
    x: 0.8, y: 0.95, w: 8.5, h: 0.4,
    fontSize: 13, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  // Flow diagram
  const steps = ["Drug +\nDisease", "13 Scientific\nAgents", "Evidence\nSynthesis", "L0-L6\nGrading", "Stakeholder\nReports"];
  steps.forEach((step, i) => {
    const x = 0.8 + i * 1.85;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.7, w: 1.6, h: 0.9, fill: { color: C.teal }, shadow: makeShadow(),
    });
    s.addText(step, {
      x, y: 1.7, w: 1.6, h: 0.9,
      fontSize: 11, fontFace: "Arial Black", color: C.white, align: "center", valign: "middle", margin: 0,
    });
    if (i < 4) {
      s.addText("→", {
        x: x + 1.53, y: 1.7, w: 0.4, h: 0.9,
        fontSize: 20, fontFace: "Calibri", color: C.seafoam, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  // 13 domains
  const domains = [
    ["Literature Analysis", "Mechanism Analysis", "Target ID"],
    ["Pathway Mapping", "Safety Analysis", "Ethnomedicine"],
    ["RWE Analysis", "Serendipity", "Omics Analysis"],
    ["Biomarker Discovery", "Clinical Grading", "Translational"],
    ["Candidate Ranking"],
  ];
  let dy = 2.9;
  domains.forEach(row => {
    row.forEach((d, i) => {
      s.addShape(pres.shapes.OVAL, {
        x: 0.8 + i * 2.2, y: dy, w: 0.22, h: 0.22, fill: { color: C.seafoam },
      });
      s.addText(d, {
        x: 1.15 + i * 2.2, y: dy - 0.02, w: 1.8, h: 0.25,
        fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0,
      });
    });
    dy += 0.4;
  });

  pageNumber(s, 5);
})();

// ═══════════════════════════════════════════
// SLIDE 6 — WHY DIFFERENT
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Why Synthera Is Different", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const diffs = [
    { title: "13 Domain-Specific Agents", body: "Not one monolithic AI — specialized agents for literature, mechanism, safety, ethnomedicine, RWE, omics, biomarkers, clinical grading, translational assessment, and ranking." },
    { title: "Evidence Traceability", body: "Every claim carries provenance — trace any finding back to its source PMID, database record, or analytical method. Full audit trail." },
    { title: "Contradiction Preservation", body: "Conflicting evidence is flagged and preserved — not smoothed over to make results look cleaner. Publication bias is assessed." },
    { title: "Explicit Evidence Grading", body: "L0-L6 causal ladder on every finding. You know if evidence is theoretical (L0), observational (L3), or real-world confirmed (L6)." },
    { title: "Governance Built-In", body: "Tenant isolation, RBAC, human review gates, injection guard, budget controls, audit trail. Suitable for regulated environments." },
    { title: "Reproducible & Interoperable", body: "Same input = consistent output. External AI agents can integrate via A2A protocol. MCP tools for extensibility." },
  ];

  diffs.forEach((d, i) => {
    const col = i % 2;
    const row = Math.floor(i / 2);
    card(s, 0.8 + col * 4.5, 1.2 + row * 1.35, 4.2, 1.15, d.title, d.body, { accent: i < 3 ? C.teal : C.seafoam });
  });
  pageNumber(s, 6);
})();

// ═══════════════════════════════════════════
// SLIDE 7 — SECTION: PRODUCT
// ═══════════════════════════════════════════
(function() {
  sectionTitle(pres, "02", "Product Vision & Current Status");
})();

// ═══════════════════════════════════════════
// SLIDE 8 — PRODUCT VISION
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Product Vision", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("From one request → evidence → reasoning → candidates → governed decision.", {
    x: 0.8, y: 0.95, w: 8.5, h: 0.4,
    fontSize: 13, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  // Flow diagram
  const stages = [
    { title: "Request", desc: "Drug + disease\nor specific\nscientific question", color: C.teal },
    { title: "13 Agents", desc: "Each domain\nanalyzed in\nparallel", color: C.seafoam },
    { title: "Synthesize", desc: "Cross-domain\nevidence fusion\ncontradiction check", color: C.mint },
    { title: "Grade", desc: "L0-L6 causal\nladder assignment\nconfidence scoring", color: C.gold },
    { title: "Report", desc: "6 stakeholder\npackages with\nfull provenance", color: C.coral },
  ];

  stages.forEach((st, i) => {
    const x = 0.5 + i * 1.9;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.6, w: 1.65, h: 1.0, fill: { color: st.color }, shadow: makeShadow(),
    });
    s.addText(st.title, {
      x, y: 1.6, w: 1.65, h: 0.4,
      fontSize: 12, fontFace: "Arial Black", color: C.white, align: "center", valign: "middle", margin: 0,
    });
    s.addText(st.desc, {
      x, y: 2.05, w: 1.65, h: 0.55,
      fontSize: 9, fontFace: "Calibri", color: C.white, align: "center", valign: "top", margin: 0,
    });
    if (i < 4) {
      s.addText("→", {
        x: x + 1.6, y: 1.6, w: 0.4, h: 1.0,
        fontSize: 22, fontFace: "Calibri", color: C.midGray, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  s.addText("Each output carries: evidence grade, confidence score, provenance, therapeutic relevance, actionable hypothesis, governance rules.", {
    x: 0.8, y: 3.0, w: 8.5, h: 0.6,
    fontSize: 12, fontFace: "Calibri", color: C.darkGray, margin: 0,
  });

  // Target customers
  statBox(s, 0.8, 3.7, 2.0, "Biotech", "Beachhead", C.teal);
  statBox(s, 3.1, 3.7, 2.0, "Pharma", "Enterprise", C.seafoam);
  statBox(s, 5.4, 3.7, 2.0, "Academic", "Validation", C.mint);
  statBox(s, 7.7, 3.7, 2.0, "Investors", "Due Diligence", C.gold);

  pageNumber(s, 8);
})();

// ═══════════════════════════════════════════
// SLIDE 9 — CURRENT STATUS
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Current Product Status", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const rows = [
    { cap: "13 Scientific Agents", status: "IMPLEMENTED", ev: "34/34 tests pass", color: C.green },
    { cap: "Interoperability Plane (A2A+MCP)", status: "IMPLEMENTED", ev: "49/49 tests pass", color: C.green },
    { cap: "Agent Card (17 skills exposed)", status: "IMPLEMENTED", ev: "Conformance verified", color: C.green },
    { cap: "Durable Persistence", status: "IMPLEMENTED", ev: "SQLite-backed, survives restart", color: C.green },
    { cap: "Tenant Isolation + RBAC", status: "IMPLEMENTED", ev: "Service, MCP, enforcer layers", color: C.green },
    { cap: "Injection Guard", status: "IMPLEMENTED", ev: "12 patterns, 3 risk levels", color: C.green },
    { cap: "Streaming (SSE)", status: "IMPLEMENTED", ev: "Publish/subscribe proven", color: C.green },
    { cap: "Live Data Engine Wiring", status: "IN PROGRESS", ev: "Simulated data only", color: C.gold },
    { cap: "Web Interface", status: "PLANNED", ev: "API-only currently", color: C.coral },
    { cap: "Customer Validation", status: "NOT STARTED", ev: "No paying customers", color: C.coral },
    { cap: "Enterprise Deployment", status: "PLANNED", ev: "Single-machine only", color: C.coral },
    { cap: "Regulatory Assessment", status: "NOT STARTED", ev: "No GxP/HIPAA review", color: C.coral },
  ];

  const headers = ["Capability", "Status", "Evidence"];
  const colW = [5.0, 1.8, 2.0];
  const tableData = [headers.map((h, i) => ({
    text: h,
    options: { fill: { color: C.navy }, color: C.white, bold: true, fontSize: 10, fontFace: "Arial Black", align: i === 0 ? "left" : "center" },
  }))];

  rows.forEach(r => {
    tableData.push([
      { text: r.cap, options: { fontSize: 10, fontFace: "Calibri", color: C.darkGray } },
      { text: r.status, options: { fontSize: 9, fontFace: "Arial Black", color: r.color, align: "center" } },
      { text: r.ev, options: { fontSize: 9, fontFace: "Calibri", color: C.midGray, align: "center" } },
    ]);
  });

  s.addTable(tableData, {
    x: 0.5, y: 1.1, w: 9.0, colW,
    border: { pt: 0.5, color: C.lightGray },
    rowH: [0.35, ...Array(rows.length).fill(0.32)],
    autoPage: false,
  });

  pageNumber(s, 9);
})();

// ═══════════════════════════════════════════
// SLIDE 10 — TECHNICAL + SCIENTIFIC MOAT
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Technical & Scientific Moat", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const tech = [
    { t: "Runtime Governance", b: "Tenant isolation, RBAC, audit trails on every action. Injection guard blocks malicious external input. Delegation loops prevented." },
    { t: "Evidence Provenance", b: "Every finding traced to source. Content hashes for tamper detection. Full reproducibility — same input = same output." },
    { t: "Durable State", b: "Missions survive process restarts (SQLite). Recover from crash. Streaming SSE for real-time progress visibility." },
  ];
  const sci = [
    { t: "13 Scientific Domains", b: "Literature, mechanism, target ID, pathway, safety, ethnomedicine, RWE, serendipity, omics, biomarkers, clinical grading, translational, ranking." },
    { t: "L0-L6 Causal Ladder", b: "Every finding explicitly graded: theoretical (L0) → real-world confirmed (L6). Confidence scores with rationale — not 'the AI says so'." },
    { t: "Contradiction Preservation", b: "Conflicting evidence flagged, not hidden. Publication bias assessed. Heterogeneity reported. Uncertainty preserved — never smoothed." },
  ];

  s.addText("Technical", { x: 0.8, y: 1.15, w: 4.0, h: 0.35, fontSize: 16, fontFace: "Arial Black", color: C.teal, margin: 0 });
  tech.forEach((item, i) => {
    card(s, 0.8, 1.55 + i * 1.25, 4.0, 1.05, item.t, item.b, { accent: C.teal });
  });

  s.addText("Scientific", { x: 5.3, y: 1.15, w: 4.0, h: 0.35, fontSize: 16, fontFace: "Arial Black", color: C.seafoam, margin: 0 });
  sci.forEach((item, i) => {
    card(s, 5.3, 1.55 + i * 1.25, 4.2, 1.05, item.t, item.b, { accent: C.seafoam });
  });
  pageNumber(s, 10);
})();

// ═══════════════════════════════════════════
// SLIDE 11 — SECTION: MARKET
// ═══════════════════════════════════════════
(function() {
  sectionTitle(pres, "03", "Market Entry & Revenue");
})();

// ═══════════════════════════════════════════
// SLIDE 12 — BUSINESS USE CASES
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Business Use Cases", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const cases = [
    { u: "Pharma Repurposing", p: "200+ shelved drugs per mid-size pharma", o: "Ranked candidate list with evidence dossiers", d: "Which 5 drugs to advance to Phase II", t: "Weeks → hours", c: C.teal },
    { u: "Supplement Discovery", p: "Nutraceutical companies seeking substantiated claims", o: "Ethnomedicine + literature + safety analysis", d: "Marketing claim substantiation", t: "Weeks → hours", c: C.seafoam },
    { u: "Clinical Development", p: "Teams evaluating repurposing candidates", o: "Translational readiness + regulatory pathway", d: "Whether to invest in Phase IIb trial", t: "Weeks → hours", c: C.mint },
    { u: "Due Diligence", p: "Investors evaluating biotech portfolios", o: "Independent evidence assessment", d: "Investment decision confidence", t: "Weeks → days", c: C.gold },
    { u: "Academic Research", p: "Researchers preparing grant applications", o: "Systematic evidence synthesis", d: "Grant proposal strength", t: "Weeks → days", c: C.coral },
    { u: "Regulatory Evidence", p: "Teams preparing 505(b)(2) submissions", o: "Multi-domain evidence package", d: "Evidence completeness for FDA", t: "Months → weeks", c: C.navy },
  ];

  cases.forEach((c, i) => {
    const y = 1.2 + i * 0.7;
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y, w: 9.0, h: 0.6, fill: { color: C.white }, shadow: makeShadow() });
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y, w: 0.06, h: 0.6, fill: { color: c.c } });
    s.addText(c.u, { x: 0.7, y: y + 0.02, w: 1.8, h: 0.25, fontSize: 11, fontFace: "Arial Black", color: C.darkGray, margin: 0 });
    s.addText(c.p, { x: 0.7, y: y + 0.28, w: 1.8, h: 0.25, fontSize: 8, fontFace: "Calibri", color: C.midGray, margin: 0 });
    s.addText(c.o, { x: 2.6, y: y + 0.02, w: 2.5, h: 0.55, fontSize: 9, fontFace: "Calibri", color: C.darkGray, margin: 0, valign: "middle" });
    s.addText(c.d, { x: 5.2, y: y + 0.02, w: 1.8, h: 0.55, fontSize: 9, fontFace: "Calibri", color: C.darkGray, margin: 0, valign: "middle" });
    s.addText(c.t, { x: 7.2, y: y + 0.02, w: 2.2, h: 0.55, fontSize: 11, fontFace: "Arial Black", color: c.c, margin: 0, valign: "middle", align: "center" });
  });
  pageNumber(s, 12);
})();

// ═══════════════════════════════════════════
// SLIDE 13 — MARKET ENTRY
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Market Entry Strategy", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  // 3 phases
  const phases = [
    { title: "PHASE 1: Beachhead", time: "Now — 6 months", body: "Mid-size biotech with shelved assets.\nPaid POC: $30-75K per engagement.\nAnalyze 5-10 drug-disease pairs.\nGoal: Case studies + first revenue.", color: C.teal },
    { title: "PHASE 2: Expand", time: "6-18 months", body: "Professional SaaS: $2-5K/month.\nAcademic partnerships for validation.\nWeb interface for non-technical users.\nGoal: Recurring revenue + publications.", color: C.seafoam },
    { title: "PHASE 3: Enterprise", time: "18-36 months", body: "Large pharma: $120-500K/year.\nPrivate cloud/on-premise deployment.\nSSO, SLA, compliance certifications.\nGoal: Enterprise contracts + strategic partnerships.", color: C.mint },
  ];

  phases.forEach((p, i) => {
    const x = 0.5 + i * 3.15;
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.3, w: 2.9, h: 3.8, fill: { color: C.white }, shadow: makeShadow(),
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x, y: 1.3, w: 2.9, h: 0.05, fill: { color: p.color },
    });
    s.addText(p.title, {
      x: x + 0.2, y: 1.5, w: 2.5, h: 0.35,
      fontSize: 14, fontFace: "Arial Black", color: p.color, margin: 0,
    });
    s.addText(p.time, {
      x: x + 0.2, y: 1.85, w: 2.5, h: 0.25,
      fontSize: 9, fontFace: "Calibri", color: C.midGray, margin: 0,
    });
    s.addShape(pres.shapes.RECTANGLE, {
      x: x + 0.2, y: 2.15, w: 1.0, h: 0.02, fill: { color: C.lightGray },
    });
    s.addText(p.body, {
      x: x + 0.2, y: 2.3, w: 2.5, h: 2.5,
      fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0,
    });
  });
  pageNumber(s, 13);
})();

// ═══════════════════════════════════════════
// SLIDE 14 — REVENUE MODELS
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Revenue Models", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const models = [
    { m: "Paid POC", price: "$30-75K", target: "Biotech", timing: "NOW", color: C.teal },
    { m: "Annual License", price: "$120-500K", target: "Pharma", timing: "NEXT", color: C.seafoam },
    { m: "Monthly SaaS", price: "$2-5K/mo", target: "Research teams", timing: "NEXT", color: C.mint },
    { m: "Per-Mission", price: "$500-5K", target: "Researchers", timing: "NEXT", color: C.gold },
    { m: "API Access", price: "$0.10-1.00/call", target: "AI platforms", timing: "LATER", color: C.coral },
    { m: "Due Diligence", price: "$5-25K/report", target: "Investors", timing: "LATER", color: C.navy },
  ];

  const headers = ["Model", "Price", "Target", "Timing"];
  const colW = [2.5, 2.0, 2.0, 1.5];
  const tableData = [headers.map(h => ({
    text: h,
    options: { fill: { color: C.navy }, color: C.white, bold: true, fontSize: 11, fontFace: "Arial Black", align: "center" },
  }))];

  models.forEach(m => {
    tableData.push([
      { text: m.m, options: { fontSize: 11, fontFace: "Calibri", color: C.darkGray, align: "center" } },
      { text: m.price, options: { fontSize: 11, fontFace: "Arial Black", color: m.color, align: "center" } },
      { text: m.target, options: { fontSize: 10, fontFace: "Calibri", color: C.darkGray, align: "center" } },
      { text: m.timing, options: { fontSize: 10, fontFace: "Calibri", color: m.color, align: "center" } },
    ]);
  });

  s.addTable(tableData, {
    x: 1.0, y: 1.2, w: 8.0, colW,
    border: { pt: 0.5, color: C.lightGray },
    rowH: [0.4, ...Array(models.length).fill(0.4)],
    autoPage: false,
  });

  s.addText("Recommended initial model: Paid POC → Annual License. Start services, graduate to platform.", {
    x: 0.8, y: 4.0, w: 8.5, h: 0.5,
    fontSize: 12, fontFace: "Calibri", color: C.teal, bold: true, margin: 0,
  });
  s.addText("All pricing is market-informed assumption — not validated willingness to pay.", {
    x: 0.8, y: 4.5, w: 8.5, h: 0.4,
    fontSize: 9, fontFace: "Calibri", color: C.midGray, margin: 0,
  });
  pageNumber(s, 14);
})();

// ═══════════════════════════════════════════
// SLIDE 15 — REVENUE SCENARIO GRAPH
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Revenue Scenarios — 3-Year Projection", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Scenarios based on stated assumptions — not guarantees.", {
    x: 0.8, y: 0.85, w: 8.5, h: 0.3,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  s.addChart(pres.charts.LINE, [
    { name: "Conservative", labels: ["Year 1", "Year 2", "Year 3"], values: [90, 360, 960] },
    { name: "Base", labels: ["Year 1", "Year 2", "Year 3"], values: [200, 880, 2140] },
    { name: "Accelerated", labels: ["Year 1", "Year 2", "Year 3"], values: [420, 1800, 4160] },
  ], {
    x: 0.8, y: 1.3, w: 5.5, h: 3.5,
    showTitle: false,
    chartColors: [C.gold, C.teal, C.seafoam],
    lineSize: 3,
    lineSmooth: true,
    catAxisLabelColor: C.darkGray,
    valAxisLabelColor: C.darkGray,
    valGridLine: { color: C.lightGray, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: true,
    legendPos: "b",
    catAxisLabelFontSize: 9,
    valAxisLabelFontSize: 9,
    valAxisFormatCode: "$#,##0",
  });

  // Key insights
  s.addText("Key Insights", {
    x: 6.7, y: 1.3, w: 2.8, h: 0.3,
    fontSize: 14, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText([
    { text: "Year 1: POC revenue dominates", options: { breakLine: true } },
    { text: "", options: { breakLine: true } },
    { text: "Year 2: License revenue exceeds POC", options: { breakLine: true } },
    { text: "", options: { breakLine: true } },
    { text: "Year 3: Enterprise contracts drive growth", options: { breakLine: true } },
    { text: "", options: { breakLine: true } },
    { text: "Gross margin: 60% → 80%", options: { breakLine: true } },
    { text: "", options: { breakLine: true } },
    { text: "Break-even: 3-5 enterprise customers", options: {} },
  ], {
    x: 6.7, y: 1.7, w: 2.8, h: 3.0,
    fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0, paraSpaceAfter: 4,
  });

  pageNumber(s, 15);
})();

// ═══════════════════════════════════════════
// SLIDE 16 — PRODUCT READINESS CURVE
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Product Readiness Curve", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  s.addChart(pres.charts.LINE, [
    {
      name: "Readiness",
      labels: ["Research\nPlatform", "Core\nProven", "POC\nReady", "Pilot\nReady", "Enterprise\nReady"],
      values: [20, 55, 70, 85, 95],
    },
  ], {
    x: 0.5, y: 1.1, w: 9.0, h: 3.5,
    showTitle: false,
    chartColors: [C.teal],
    lineSize: 4,
    lineSmooth: true,
    showValue: true,
    dataLabelPosition: "t",
    dataLabelColor: C.teal,
    dataLabelFontSize: 11,
    catAxisLabelColor: C.darkGray,
    valAxisLabelColor: C.darkGray,
    valGridLine: { color: C.lightGray, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: false,
    catAxisLabelFontSize: 10,
    valAxisLabelFontSize: 9,
    valAxisMinVal: 0,
    valAxisMaxVal: 100,
    valAxisFormatCode: "0\"%\"",
  });

  s.addText([{ text: "\u25cf ", options: {} }, { text: "We are here: Core platform proven (83/83 tests). Next: Live data + first POC.", options: {} }], {
    x: 0.8, y: 4.8, w: 8.5, h: 0.4,
    fontSize: 11, fontFace: "Calibri", color: C.darkGray, margin: 0,
  });
  pageNumber(s, 16);
})();

// ═══════════════════════════════════════════
// SLIDE 17 — RISK REDUCTION CURVE
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Risk Reduction Curve", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Risk decreases as each capability layer is validated.", {
    x: 0.8, y: 0.85, w: 8.5, h: 0.3,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  s.addChart(pres.charts.BAR, [{
    name: "Risk Level",
    labels: ["No\nPlatform", "After Core\nTests", "After Live\nData", "After First\nPOC", "After\nValidation", "After\nEnterprise"],
    values: [100, 65, 45, 30, 18, 8],
  }], {
    x: 0.5, y: 1.2, w: 9.0, h: 3.6,
    barDir: "col",
    showTitle: false,
    chartColors: [C.coral],
    showValue: true,
    dataLabelPosition: "outEnd",
    dataLabelColor: C.coral,
    dataLabelFontSize: 11,
    catAxisLabelColor: C.darkGray,
    valAxisLabelColor: C.darkGray,
    valGridLine: { color: C.lightGray, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: false,
    catAxisLabelFontSize: 9,
    valAxisLabelFontSize: 9,
    valAxisMinVal: 0,
    valAxisMaxVal: 110,
    valAxisFormatCode: "0\"%\"",
  });

  pageNumber(s, 17);
})();

// ═══════════════════════════════════════════
// SLIDE 18 — ENTERPRISE VALUE CURVE
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Enterprise Value Curve", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  s.addChart(pres.charts.LINE, [
    { name: "Without acceleration", labels: ["Now", "6 mo", "12 mo", "18 mo", "24 mo"], values: [30, 40, 55, 70, 85] },
    { name: "With acceleration", labels: ["Now", "6 mo", "12 mo", "18 mo", "24 mo"], values: [30, 55, 75, 90, 98] },
  ], {
    x: 0.5, y: 1.1, w: 5.5, h: 3.8,
    showTitle: false,
    chartColors: [C.midGray, C.teal],
    lineSize: 3,
    lineSmooth: true,
    catAxisLabelColor: C.darkGray,
    valAxisLabelColor: C.darkGray,
    valGridLine: { color: C.lightGray, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: true,
    legendPos: "b",
    catAxisLabelFontSize: 9,
    valAxisLabelFontSize: 9,
    valAxisMinVal: 0,
    valAxisMaxVal: 100,
    valAxisFormatCode: "0\"%\"",
  });

  s.addText("Accelerator Impact", {
    x: 6.5, y: 1.2, w: 3.0, h: 0.3,
    fontSize: 14, fontFace: "Arial Black", color: C.teal, margin: 0,
  });
  s.addText([
    { text: "Faster time to first POC", options: { bullet: true, breakLine: true } },
    { text: "Industry connections", options: { bullet: true, breakLine: true } },
    { text: "Seed funding for live data", options: { bullet: true, breakLine: true } },
    { text: "Mentorship for enterprise sales", options: { bullet: true, breakLine: true } },
    { text: "Validation partnerships", options: { bullet: true, breakLine: true } },
    { text: "6-12 month acceleration vs organic", options: { bullet: true } },
  ], {
    x: 6.5, y: 1.7, w: 3.0, h: 3.0,
    fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0, paraSpaceAfter: 6,
  });

  pageNumber(s, 18);
})();

// ═══════════════════════════════════════════
// SLIDE 19 — FLAT/DELAY CURVE
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("The Cost of Inaction", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Without continued investment, Synthera remains a research tool — not a product.", {
    x: 0.8, y: 0.85, w: 8.5, h: 0.3,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  s.addChart(pres.charts.LINE, [
    { name: "With investment", labels: ["Now", "3 mo", "6 mo", "12 mo", "18 mo"], values: [35, 55, 75, 88, 95] },
    { name: "No investment (flat)", labels: ["Now", "3 mo", "6 mo", "12 mo", "18 mo"], values: [35, 40, 42, 45, 48] },
  ], {
    x: 0.5, y: 1.2, w: 9.0, h: 3.5,
    showTitle: false,
    chartColors: [C.teal, C.midGray],
    lineSize: 3,
    lineSmooth: true,
    catAxisLabelColor: C.darkGray,
    valAxisLabelColor: C.darkGray,
    valGridLine: { color: C.lightGray, size: 0.5 },
    catGridLine: { style: "none" },
    showLegend: true,
    legendPos: "b",
    catAxisLabelFontSize: 10,
    valAxisLabelFontSize: 9,
    valAxisMinVal: 0,
    valAxisMaxVal: 100,
    valAxisFormatCode: "0\"%\"",
  });

  s.addText("Without investment: no live data, no UI, no customers, no validation. Value flatlines.", {
    x: 0.8, y: 4.9, w: 8.5, h: 0.3,
    fontSize: 10, fontFace: "Calibri", color: C.coral, margin: 0,
  });
  pageNumber(s, 19);
})();

// ═══════════════════════════════════════════
// SLIDE 20 — SECTION: ROADMAP
// ═══════════════════════════════════════════
(function() {
  sectionTitle(pres, "04", "Roadmap & Milestones");
})();

// ═══════════════════════════════════════════
// SLIDE 21 — WAVE ROADMAP
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Recovery Wave Roadmap", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Each wave unlocks specific business and scientific capabilities.", {
    x: 0.8, y: 0.85, w: 8.5, h: 0.3,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  const waves = [
    { w: "R3", title: "Core Interop", impact: "A2A server + client, MCP, durable persistence", color: C.green },
    { w: "R4", title: "Scientific Agents", impact: "13 domain agents, typed findings, evidence grading", color: C.green },
    { w: "R5", title: "Live Data", impact: "Wire to PubMed, ChEMBL, DrugBank. Real evidence.", color: C.teal },
    { w: "R6", title: "UI + POC", impact: "Web interface. First paid POC delivery.", color: C.seafoam },
    { w: "R7", title: "Validation", impact: "Independent scientific validation. Published results.", color: C.mint },
    { w: "R8", title: "Enterprise", impact: "SSO, SLA, compliance. Enterprise deployment.", color: C.gold },
  ];

  waves.forEach((w, i) => {
    const x = 0.5 + i * 1.55;
    // Completed check for R3/R4
    const completed = i < 2;
    s.addShape(pres.shapes.OVAL, {
      x: x + 0.55, y: 1.35, w: 0.4, h: 0.4, fill: { color: completed ? C.green : w.color },
    });
    s.addText(completed ? "✓" : String(i + 1), {
      x: x + 0.55, y: 1.35, w: 0.4, h: 0.4,
      fontSize: 14, fontFace: "Arial Black", color: C.white, align: "center", valign: "middle", margin: 0,
    });
    s.addText(w.w, {
      x: x, y: 1.85, w: 1.5, h: 0.3,
      fontSize: 12, fontFace: "Arial Black", color: w.color, align: "center", margin: 0,
    });
    s.addText(w.title, {
      x: x, y: 2.15, w: 1.5, h: 0.3,
      fontSize: 9, fontFace: "Calibri", color: C.darkGray, align: "center", margin: 0,
    });
    s.addText(w.impact, {
      x: x, y: 2.5, w: 1.5, h: 0.8,
      fontSize: 8, fontFace: "Calibri", color: C.midGray, align: "center", margin: 0,
    });
    // Connectors
    if (i < 5) {
      s.addText("─", {
        x: x + 0.95, y: 1.35, w: 0.65, h: 0.4,
        fontSize: 14, fontFace: "Calibri", color: C.lightGray, align: "center", valign: "middle", margin: 0,
      });
    }
  });

  s.addText([
    { text: "✓ ", options: { color: C.green } },
    { text: "R3-R4 Complete. R5-R8 require accelerator support for live data, UI, validation, and enterprise readiness.", options: {} },
  ], {
    x: 0.8, y: 3.6, w: 8.5, h: 0.5,
    fontSize: 11, fontFace: "Calibri", color: C.darkGray, margin: 0,
  });

  pageNumber(s, 21);
})();

// ═══════════════════════════════════════════
// SLIDE 22 — NEXT 5 ACTIONS
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Next 5 Value-Creating Actions", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const actions = [
    { n: "1", a: "Wire scientific agents to live data engines", b: "Real drug data → usable product", t: "4 weeks", r: "$90K-200K POC", c: C.teal },
    { n: "2", a: "Deliver first paid POC with biotech partner", b: "Revenue + case study + market validation", t: "8 weeks", r: "$45K first revenue", c: C.seafoam },
    { n: "3", a: "Build minimal web interface", b: "Non-technical user access → broader market", t: "6 weeks", r: "Enables SaaS model", c: C.mint },
    { n: "4", a: "Publish technical whitepaper", b: "Scientific credibility → accelerator applications", t: "2 weeks", r: "Opens grant funding", c: C.gold },
    { n: "5", a: "Independent validation study with academic partner", b: "Third-party evidence → enterprise confidence", t: "12 weeks", r: "Unlocks pharma contracts", c: C.coral },
  ];

  actions.forEach((a, i) => {
    const y = 1.2 + i * 0.85;
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y, w: 9.0, h: 0.72, fill: { color: C.white }, shadow: makeShadow() });
    s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y, w: 0.06, h: 0.72, fill: { color: a.c } });
    s.addText(a.n, { x: 0.7, y: y + 0.08, w: 0.4, h: 0.55, fontSize: 24, fontFace: "Arial Black", color: a.c, align: "center", valign: "middle", margin: 0 });
    s.addText(a.a, { x: 1.2, y: y + 0.05, w: 3.0, h: 0.3, fontSize: 12, fontFace: "Arial Black", color: C.darkGray, margin: 0 });
    s.addText(a.b, { x: 1.2, y: y + 0.38, w: 3.0, h: 0.3, fontSize: 9, fontFace: "Calibri", color: C.midGray, margin: 0 });
    s.addText(a.t, { x: 4.5, y: y + 0.08, w: 1.5, h: 0.55, fontSize: 10, fontFace: "Calibri", color: C.darkGray, align: "center", valign: "middle", margin: 0 });
    s.addText(a.r, { x: 6.2, y: y + 0.08, w: 3.2, h: 0.55, fontSize: 10, fontFace: "Calibri", color: a.c, align: "center", valign: "middle", margin: 0 });
  });

  pageNumber(s, 22);
})();

// ═══════════════════════════════════════════
// SLIDE 23 — COMPETITIVE POSITION
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Competitive Position", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  const headers = ["Capability", "Synthera", "Gen AI", "Literature DBs", "Drug Platforms", "Consulting"];
  const colW = [2.0, 1.3, 1.3, 1.4, 1.4, 1.4];
  const rows = [
    ["Multi-domain evidence", "13 domains", "General only", "Partial", "Limited", "Manual"],
    ["Claim provenance", "✓ Every claim", "✗", "✗", "Partial", "Manual"],
    ["Contradiction handling", "✓ Preserved", "✗ Smoothed", "✗", "✗", "Manual"],
    ["Evidence grading", "✓ L0-L6", "✗", "✗", "Partial", "Manual"],
    ["Governance/audit", "✓ Full trail", "✗", "✗", "Limited", "Manual"],
    ["Reproducibility", "✓ Deterministic", "✗", "✓", "✓", "✗"],
    ["Human review gates", "✓ Built-in", "✗", "✗", "Limited", "N/A"],
    ["External agent interop", "✓ A2A + MCP", "✗", "✗", "✗", "✗"],
  ];

  const tableData = [headers.map(h => ({
    text: h,
    options: { fill: { color: C.navy }, color: C.white, bold: true, fontSize: 9, fontFace: "Arial Black", align: "center" },
  }))];

  rows.forEach((r, ri) => {
    tableData.push(r.map((cell, ci) => ({
      text: cell,
      options: {
        fontSize: 9,
        fontFace: ci === 1 ? "Arial Black" : "Calibri",
        color: ci === 1 ? C.teal : (ci === 0 ? C.darkGray : C.midGray),
        align: ci === 0 ? "left" : "center",
        fill: ri % 2 === 0 ? { color: C.white } : { color: C.cream },
      },
    })));
  });

  s.addTable(tableData, {
    x: 0.3, y: 1.1, w: 9.4, colW,
    border: { pt: 0.5, color: C.lightGray },
    rowH: [0.35, ...Array(rows.length).fill(0.32)],
    autoPage: false,
  });

  s.addText("Synthera combines automated evidence, scientific reasoning with uncertainty, governance, and reproducibility — none of which general AI or databases provide.", {
    x: 0.8, y: 4.8, w: 8.5, h: 0.4,
    fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0,
  });
  pageNumber(s, 23);
})();

// ═══════════════════════════════════════════
// SLIDE 24 — SECTION: ASK
// ═══════════════════════════════════════════
(function() {
  sectionTitle(pres, "05", "Investment Opportunity");
})();

// ═══════════════════════════════════════════
// SLIDE 25 — FUNDING USE
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Funding Use — Accelerator / Seed", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });
  s.addText("Proposed allocation: $50-150K seed/accelerator funding.", {
    x: 0.8, y: 0.85, w: 8.5, h: 0.3,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });

  s.addChart(pres.charts.PIE, [{
    name: "Allocation",
    labels: ["Engineering\n(live data)", "POC Delivery", "Scientific\nValidation", "Security /\nCompliance", "Business\nDevelopment", "Infrastructure"],
    values: [35, 20, 15, 10, 10, 10],
  }], {
    x: 0.3, y: 1.2, w: 5.0, h: 4.0,
    showPercent: true,
    showTitle: false,
    chartColors: [C.teal, C.seafoam, C.mint, C.gold, C.coral, C.midGray],
    showLegend: false,
  });

  // Legend
  const items = [
    { label: "Engineering (live data wiring)", pct: "35%", color: C.teal },
    { label: "POC delivery", pct: "20%", color: C.seafoam },
    { label: "Scientific validation", pct: "15%", color: C.mint },
    { label: "Security / compliance", pct: "10%", color: C.gold },
    { label: "Business development", pct: "10%", color: C.coral },
    { label: "Infrastructure", pct: "10%", color: C.midGray },
  ];
  items.forEach((item, i) => {
    const y = 1.3 + i * 0.55;
    s.addShape(pres.shapes.RECTANGLE, { x: 5.8, y: y + 0.05, w: 0.25, h: 0.25, fill: { color: item.color } });
    s.addText(item.label, { x: 6.2, y, w: 2.2, h: 0.25, fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0 });
    s.addText(item.pct, { x: 8.4, y, w: 0.8, h: 0.25, fontSize: 10, fontFace: "Arial Black", color: item.color, align: "right", margin: 0 });
  });

  pageNumber(s, 25);
})();

// ═══════════════════════════════════════════
// SLIDE 26 — INVESTMENT MILESTONES + RISKS
// ═══════════════════════════════════════════
(function() {
  const s = lightSlide(pres);
  s.addText("Milestones & Risks", {
    x: 0.8, y: 0.35, w: 8.5, h: 0.6,
    fontSize: 28, fontFace: "Arial Black", color: C.navy, margin: 0,
  });

  // Milestones
  s.addText("Investment Triggers", { x: 0.8, y: 1.1, w: 4.0, h: 0.3, fontSize: 14, fontFace: "Arial Black", color: C.teal, margin: 0 });
  const milestones = [
    "First live-data workflow → Product credibility",
    "First independent validation → Scientific credibility",
    "First paid POC → Revenue proof → Valuation increase",
    "First repeat customer → Business model validated",
    "First enterprise contract → Growth round trigger",
  ];
  milestones.forEach((m, i) => {
    s.addText([
      { text: "● ", options: { color: C.teal } },
      { text: m, options: {} },
    ], {
      x: 0.8, y: 1.45 + i * 0.35, w: 4.2, h: 0.3,
      fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0,
    });
  });

  // Risks
  s.addText("Top Risks", { x: 5.3, y: 1.1, w: 4.0, h: 0.3, fontSize: 14, fontFace: "Arial Black", color: C.coral, margin: 0 });
  const risks = [
    { r: "Scientific accuracy unproven", p: "HIGH", impact: "CRITICAL" },
    { r: "No customer validation", p: "HIGH", impact: "CRITICAL" },
    { r: "Solo founder dependency", p: "HIGH", impact: "MEDIUM" },
    { r: "AI model dependency", p: "MEDIUM", impact: "HIGH" },
    { r: "Competitor entry", p: "MEDIUM", impact: "MEDIUM" },
    { r: "Regulatory overreach", p: "LOW", impact: "HIGH" },
  ];
  risks.forEach((risk, i) => {
    const y = 1.45 + i * 0.48;
    s.addShape(pres.shapes.RECTANGLE, { x: 5.3, y, w: 4.2, h: 0.38, fill: { color: C.white }, shadow: makeShadow() });
    s.addShape(pres.shapes.RECTANGLE, { x: 5.3, y, w: 0.04, h: 0.38, fill: { color: risk.impact === "CRITICAL" ? C.red : C.gold } });
    s.addText(risk.r, { x: 5.5, y: y + 0.02, w: 2.4, h: 0.34, fontSize: 10, fontFace: "Calibri", color: C.darkGray, margin: 0, valign: "middle" });
    s.addText(`P:${risk.p}`, { x: 8.0, y: y + 0.02, w: 0.7, h: 0.17, fontSize: 7, fontFace: "Arial Black", color: C.coral, align: "center", margin: 0 });
    s.addText(`I:${risk.impact}`, { x: 8.0, y: y + 0.19, w: 1.4, h: 0.17, fontSize: 7, fontFace: "Arial Black", color: C.red, align: "center", margin: 0 });
  });

  pageNumber(s, 26);
})();

// ═══════════════════════════════════════════
// SLIDE 27 — FINAL OPPORTUNITY
// ═══════════════════════════════════════════
(function() {
  const s = pres.addSlide();
  s.background = { color: C.darkNavy };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.08, fill: { color: C.teal } });

  s.addText("Synthera is not yet an enterprise-ready product.", {
    x: 0.8, y: 0.8, w: 8.5, h: 0.6,
    fontSize: 18, fontFace: "Calibri", color: C.midGray, margin: 0,
  });
  s.addText("But it is a strong, differentiated scientific-AI opportunity.", {
    x: 0.8, y: 1.3, w: 8.5, h: 0.8,
    fontSize: 32, fontFace: "Arial Black", color: C.white, margin: 0,
  });

  s.addShape(pres.shapes.RECTANGLE, {
    x: 0.8, y: 2.3, w: 1.8, h: 0.04, fill: { color: C.teal },
  });

  s.addText([
    { text: "83/83 tests passing. 13 scientific agents. 17 A2A skills. Clear roadmap. ", options: { breakLine: true } },
    { text: "Multiple revenue paths. High upside if next milestones are completed.", options: {} },
  ], {
    x: 0.8, y: 2.6, w: 8.5, h: 1.0,
    fontSize: 14, fontFace: "Calibri", color: C.seafoam, margin: 0,
  });

  // Key stats
  statBox(s, 0.8, 3.8, 2.0, "83", "Tests Passing", C.teal);
  statBox(s, 3.1, 3.8, 2.0, "13", "Scientific Agents", C.seafoam);
  statBox(s, 5.4, 3.8, 2.0, "17", "A2A Skills", C.mint);
  statBox(s, 7.7, 3.8, 2.0, "$90K-4M", "Revenue Range", C.gold);

  s.addText("ACCELERATOR_REVIEW_READY  |  synthera-2  |  August 2026", {
    x: 0.8, y: 5.1, w: 8.5, h: 0.4,
    fontSize: 11, fontFace: "Calibri", color: C.midGray, margin: 0,
  });
})();

// ═══════════════════════════════════════════
// WRITE FILE
// ═══════════════════════════════════════════
pres.writeFile({ fileName: "/data/workspace/Synthera-2/.hermes/BUSINESS_ACCELERATOR_INVESTOR_DECK.pptx" })
  .then(() => console.log("DECK GENERATED SUCCESSFULLY"))
  .catch(err => console.error("ERROR:", err));
