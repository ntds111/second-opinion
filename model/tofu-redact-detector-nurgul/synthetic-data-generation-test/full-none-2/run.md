# Test full run: none-2 (top-up of "none")

- Parent: D0 `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (root)
- Why: D1g ("none") gave 31 rows, but only 17 have an empty answer. The shared generation instructions ("Besides the focus a chunk is written for, it can hold other findings") override the mutator value "a chunk with nothing to list". 22 empty rows are needed
- Override: as full-none, plus `test_generation_target: 14`, `base.random_seed: 124` (new mutator draws)
- Price (dry run): $0.05
- New Dataset: `98177ed7-ebc0-4f97-a5dc-cd3fcf4825f4` · https://app.distillabs.ai/datasets/98177ed7-ebc0-4f97-a5dc-cd3fcf4825f4
- Status: submitted
