# Coverage limitations

This freeze is **a limited automated silver/contract evaluation sample**. It is not a broad or independently validated SEC financial benchmark.

- The 50 narrative questions concentrate on employee-count topics; passage performance cannot be generalized to the diversity of 10-K narrative disclosures.
- Sampling is biased toward December fiscal-year-end issuers.
- Missing indexed chunks and source-passage selection introduce coverage and label-selection bias.
- Production chunks do not carry accession or section metadata. `period_end` and `filed_date` are also unavailable in the recorded index metadata.
- CIK/year pre-filtering can saturate filing-level ranking diagnostics, making high document Recall/MRR uninformative about passage quality.
- All narrative labels are automated Tier B silver evidence. There are no human-reviewed gold spans.
- There are zero independently corroborated exact-fact references. All 50 exact-fact rows remain quarantined despite same-source consistency checks.
- The 70 Tier C rows test contracts only, not factual answer quality.
- Protected TEST content was not opened, so text overlap with TEST remains unknown. Its digest was read only from the protected split manifest.
- No real retrieval, generation, judging, latency measurement, or end-to-end backend-call observation occurred in this task.

Any later report must retain these warnings, publish actual per-metric denominators, and avoid claims about broad SEC coverage, human-grade gold quality, or production answer quality.
