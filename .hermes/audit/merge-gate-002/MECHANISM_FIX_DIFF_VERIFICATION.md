# Mechanism Fix Diff Verification — MERGE-GATE-002

## Branch
- **fix/canonical-mechanism-contamination** at `98a0c0e`
- **Parent:** 23cd523

## Exact 4 changed lines

### Change 1: Line 189 — _classify_drug default
```diff
-        return "AMPK"  # default for metformin
+        return "UNKNOWN"  # INSUFFICIENT_EVIDENCE — no default mechanism
```

### Change 2: Lines 191-194 — _get_pathways fallback
```diff
-    def _get_pathways(self, drug_class: str) -> list[str]:
-        return self.KNOWN_PATHWAYS.get(drug_class, self.KNOWN_PATHWAYS["AMPK"])
+    def _get_pathways(self, drug_class: str) -> list[str]:
+        if drug_class == "UNKNOWN":
+            return []
+        return self.KNOWN_PATHWAYS.get(drug_class, [])
```

### Change 3: Line 228 — BiologicalProcessNode initial default
```diff
-        drug_class = "AMPK"
+        drug_class = "UNKNOWN"
```

### Change 4: Line 237 — BiologicalProcessNode fallback
```diff
-        processes = self.PROCESS_MAP.get(drug_class, self.PROCESS_MAP["AMPK"])
+        processes = self.PROCESS_MAP.get(drug_class, [])
```

## Verification

All 4 changes independently verified in the current source file.
No other lines in mechanism.py were modified.
