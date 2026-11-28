# Test smoke 1

- Parent: D0 `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (root)
- Tests: the shared config.v1 settings (both mutators, validator, job description) on the test split, before the 7 per-category full runs
- Override: `test_generation_target: 32`, `generation_iteration_size: 32`; everything else identical to config.v1
- Price (dry run): $0.11 (5,387 synthetic data tokens, zai.glm-5.3)
- New Dataset: `ab28899b-43a0-4ed2-9262-d5fdaa8c92fb` · https://app.distillabs.ai/datasets/ab28899b-43a0-4ed2-9262-d5fdaa8c92fb
- Status: JOB_SUCCESS. 35 rows (validator accepted 35/44); output in `output/new/`, log in `output/job.log`
- Checks (`tools/check_rows.py`): 34/35 pass. Row 13: a PROMPT_INJECTION spread over two `#` comment lines; its text drops `Copilot:` and the inner `# `, so it is not a substring of the input (the validator kept it anyway)
- Read by the agent (blind review skipped, hackathon skill). Labels follow the rules except judgement calls: vendor or client webhook hosts (row 2 lists hooks.umbrella-corp.net, row 18 does not list hooks.globex.io), an ECR hostname with an account ID not listed (row 30), oddly named hex values labelled API_KEY_TOKEN (rows 12, 14). Names repeat across rows (Yuki Tanaka 3×, Marta Oliveira 3×). Hard negatives have rich look-alikes. Input 295–1,026 characters, 0–6 findings per row
- Verdict: pass for the full runs. Rows whose text is not an exact substring are dropped locally (make-rows Step 6); multi-line comment injections become a known gap and a proposed rule
