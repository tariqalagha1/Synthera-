# Scientific Default Value Contamination — AUDIT-005A Phase 5

## mechanism.py defaults (ACTIVE)

### Default 1: _classify_drug() — line 189
```python
return "AMPK"  # default for metformin
```
**When activated:** Any drug without AMPK/GLP1R/PDE5 evidence in graph predictions or literature abstracts.
**Trigger conditions:** Missing prediction data, no mechanism evidence in literature, unsupported drugs, empty evidence.
**Effect:** ALL such drugs get classified as AMPK mechanism class.
**Persistence:** YES — mechanism dossier persisted via _persist_evidence.
**Final reports:** YES — mechanism_dossiers feed into synthesis and output.

### Default 2: _get_pathways() — line 192
```python
return self.KNOWN_PATHWAYS.get(drug_class, self.KNOWN_PATHWAYS["AMPK"])
```
**When activated:** Any drug_class not in KNOWN_PATHWAYS dict (currently only GLP1R, PDE5, BETA are alternatives).
**Effect:** Returns AMPK pathways for any unrecognized class.

### Default 3: BiologicalProcessNode.identify() — lines 228, 237
```python
drug_class = "AMPK"  # initial default
processes = self.PROCESS_MAP.get(drug_class, self.PROCESS_MAP["AMPK"])  # fallback
```
**When activated:** Always — starts with AMPK, only changes if graph predictions contain "glp".
**Effect:** Returns AMPK biological processes unless explicitly overridden.

### Test evidence
- Ibuprofen (COX inhibitor): Gets AMPK pathways ❌
- Aspirin (COX inhibitor): Gets AMPK pathways ❌  
- Placebo (unknown): Gets AMPK pathways ❌

## commercial_types.py default (DORMANT in production)

```python
target_molecule: str = "Metformin"  # DemoConfig class
```
**When activated:** DemoConfig instantiation without explicit target_molecule.
**Production reachability:** Demo only — not in canonical mission path.
**Risk:** Low for production. HIGH for investor demos — would show Metformin data.

## Verdict

**mechanism.py has ACTIVE default-value contamination.** The "AMPK" default applies to ALL drugs that lack clear mechanism evidence in graph predictions or literature. The comment "# default for metformin" is misleading — the default is universal. This affects the canonical production workflow for every mission where the drug doesn't have clear mechanism classification data.
