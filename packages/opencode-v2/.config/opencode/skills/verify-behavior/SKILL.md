---
name: Verify behavior
description: Verify a specific behavior or performance claim with fresh, repeatable evidence.
---

# Verify behavior

1. State a falsifiable claim: condition, metric or observation, and expected
   threshold. Ask for clarification only when choosing the condition would
   materially change the check.
2. Exercise the smallest local surface that can disprove the claim. Use a
   focused existing check or the real entry point. For an improvement or
   causation claim, capture a baseline and treatment using matching inputs,
   commands, and environment.
3. Keep only the evidence needed to decide the claim and follow project
   rules for private test artifacts. Do not include sensitive inputs, HTTP
   bodies, or prompt contents in reports.
4. Return `VERIFIED`, `NOT VERIFIED`, or `INCONCLUSIVE`, the exact claim,
   observed commands and results, and any material confound. A passing test
   is evidence only for the behavior it exercises.
