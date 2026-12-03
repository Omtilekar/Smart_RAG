# Coverage and bias

- The last available candidate is 162/200 and lacks 38 narrative questions. It cannot represent the planned distribution.
- Exact-fact selection is restricted to December fiscal-year-end filers because fiscal-year alignment was verified only there. Results cannot generalize to other fiscal calendars.
- In the 5.1o sample, 73 of 150 FY2018 XBRL-era filers had no 10-K chunks. Missing-chunk filings and corpus gaps constrain eligible company/year pairs.
- The 12 narrative rows were chosen from existing production chunks by metadata and drafted from those passages. This conditions the benchmark on retrievable corpus content and introduces source-selection bias.
- Production chunks have null accession, period end, filed date, and section title. Accession/filing-date/section metrics are `NOT_COMPARABLE`; these fields must not be inferred from CIK/year.
- CIK/year pre-filtering can make filing-level Recall and MRR trivially high. Passage metrics are primary for the filtered arm. Any unfiltered arm must be separately authorized, run, and reported.
- Available 5.1o candidate contamination is `UNKNOWN` for all 162 rows despite zero matches in the bounded historical scan. Absence of a found collision is not proof of no contamination.
- Eligible company/year pairs: none attested for 5.1q. Excluded pairs: every pair in the incomplete 5.1o candidate until 5.1p evidence and eligibility are supplied.
