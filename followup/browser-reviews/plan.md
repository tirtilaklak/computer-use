# Choosing a demonstration after one favorable review

Fixed locally on 1 January 2027 before reading the records. We had read the dataset card, its file sizes and the source paper, including its agreement rates and 0.8 threshold. No public registration or independent timestamp.

**Question.** A curator wants a successful browser demonstration with a defensible sequence of actions. Among runs marked successful by the Universal Verifier, how many would still qualify if every archived reviewer had to accept the outcome and process independently, before seeing the verifier?

Use only the public Browserbase Online-Mind2Web split of Microsoft CUAVerifierBench at revision `c19eb323cd802add5c3d2840ff13044061364867`. Join one trajectory per task to individual ratings by task ID. Require independent rows with distinct reviewer codes within task, at least two for each run. Report coverage. If keys or labels prevent the planned calculation, state what failed and preserve this note before changing the method. Do not read comments, identities, screenshots, agent transcripts or instructions for scoring.

1. Start with the current binary Universal Verifier success field. Count runs unanimously successful on the blind binary outcome labels, then require the same reviewers also to accept the process on the blind binary process labels. The difference is the primary count. A missing or ambiguous label supplies no approval. Show any such labels separately.
2. Choose one reviewer per run uniformly among its recorded reviewers. Count the expected number of approved runs with favorable judgments of both outcome and process by that same reviewer. Then choose two different reviewers without replacement and require approval from both. Report the expected loss, the range over possible selections and the all-reviewer count. Show how many second checks a curator would need in expectation if a second check occurs only after a favorable first one.
3. Repeat using an individual blind process score of at least 0.8 in place of binary process approval. Repeat the primary analysis with both machine outcome and machine process score of at least 0.8 required at the start. Check robustness to omitting one website or reviewer at a time. Restrict separately to runs with exactly two reviews.
4. Verify counts by a second calculation and compare published inter-reviewer frequencies where compatible. The estimand is the archived finite set of browser runs. Do not treat reviewer assignments across runs as independent observations. Do not infer true task performance, timeliness, actual curator choices, teaching effectiveness, detection of recording duplicates, or the ability to supply two runs for one task.

Musa Emin Ozdem · ScienceToStartup · Prepared with OpenAI Codex.
