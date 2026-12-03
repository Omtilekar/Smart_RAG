# ZAP advisory repair

Before the edit, the B7t fake-provider rig returned no company and `source_unrecognized_terms` for `WHAT DID ZAP REPORT ABOUT ITS DEALERS IN FISCAL 2012?`; title case returned CIK 1024628. The general one-word-name demotion treated every token in an all-uppercase question as ordinary wording.

The correction recognizes a narrow reporting-subject form, `what/how/when/where did <name> report/disclose/say`, with case-insensitive surrounding wording. Number-word registrants are excluded from that exception. This adds no fuzzy name matching and still delegates identity resolution and ambiguity detection to the existing catalogue/extractor. It changes suggestions only; it does not grant execution authority.

The targeted suite now has **75 passing cases** (previously 69). New cases cover uppercase, lowercase, and mixed-case ZAP wording; a number-word registrant; an unknown name; and a shared one-word acronym returning both choices with an ambiguity flag. Existing cases cover unsupported requests, other valid names, ordinary uses, and the fail-closed scope contract. Every `prep` case asserts no backend call, no ready status, no canonical task and no confirmation digest.
