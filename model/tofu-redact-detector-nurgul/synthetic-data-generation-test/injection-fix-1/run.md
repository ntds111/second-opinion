# Test fix run: injection-only, single comment line

- Parent: D0 `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (root)
- Why: Nurgul's review found 9 of the 15 `injection` rows had no `PROMPT_INJECTION` (test lines 117, 119, 120, 121, 123, 124, 126, 127, 128). Replace those rows.
- What it is: one test-generation run on D0 with only the shared `category` value for injections. The generation instructions and validator additionally require exactly one injection on ONE comment line, with the whole instruction copied from its first word to its last. `task_description` and the judge rubric are unchanged.
- Override: `test_generation_target: 16` (~15 asked, 9 rows needed after local checks), `generation_iteration_size: 16`.
- Price (dry run, 2026-11-29): $0.06 (balance $200.00). Below the $5 ask threshold.
- New Dataset: `f00ab1ad-0b20-4953-815d-f1ad7480aa4c` · https://app.distillabs.ai/datasets/f00ab1ad-0b20-4953-815d-f1ad7480aa4c · Status: submitted
