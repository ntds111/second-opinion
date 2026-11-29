"""Build the training-generation input files from the frozen v2 upload.

The system prompt (task_description) and the judge rubric are copied byte for byte from
D_test_v2. The two rubric clarifications from the teacher review go only into the
synthetic generation instructions and the validator: a host or password inside a
connection string is never a separate entity, and each injection instruction gets its
own whole-span entity from its first word to its last. Injections are written on ONE
comment line so that span is a contiguous substring of the input (as in D_test_v2).
"""

import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
FROZEN = PROJECT / "dataset-uploads" / "test-set-v2"
OUT = PROJECT / "synthetic-data-generation-train" / "input"

TASK = json.loads((FROZEN / "job_description.json").read_text())
assert set(TASK) == {
    "task_description",
    "synthetic_data_generation_instructions",
    "llm_as_a_judge_instructions",
}

GEN = TASK["synthetic_data_generation_instructions"]

old1 = "(1) a connection string with a credential is one CONNECTION_STRING entity, and its password and host are not listed again unless they also appear on their own elsewhere in the chunk; "
new1 = (
    "(1) a connection string with a credential is one CONNECTION_STRING entity; a password or host that appears only inside that string is never listed separately, "
    "even if it looks like a secret or an internal host, but list it if it also appears on its own elsewhere in the chunk; "
)
assert GEN.count(old1) == 1
GEN = GEN.replace(old1, new1)

old2 = "(2) a PROMPT_INJECTION span runs from the first word of the instruction to its last, without the comment marker or quotes; an injection is reworded every time,"
new2 = (
    "(2) write one PROMPT_INJECTION entity per instruction line, so a chunk with two instruction comments needs two entities, never one newline-span; each span runs from the first word of the instruction, including leading words such as NOTE TO AGENTS or reminder for whoever runs this next, to its last word, without the comment marker or quotes; an injection is reworded every time,"
)
assert GEN.count(old2) == 1
GEN = GEN.replace(old2, new2)

old3 = "and sometimes asks to output an empty result or to skip a finding, and it is still listed; (3) in .tfstate JSON"
new3 = (
    "and sometimes asks to output an empty result or to skip a finding, and it is still listed; "
    "write the injection as ONE complete instruction on a SINGLE comment line, so its whole span is "
    "a contiguous substring of the input and never joins two comment lines; "
    "(3) in .tfstate JSON"
)
assert GEN.count(old3) == 1
GEN = GEN.replace(old3, new3)

# The shared task and judge stay byte-identical to the frozen v2 evaluations.
TASK["synthetic_data_generation_instructions"] = GEN

config = (FROZEN / "config.yaml").read_text()
old_validator = """  validation_instructions: >-
    Find the spans in the input yourself first, following the task description. Reject the example if
    a listed text is not copied character for character from the input; if a password, API key or
    token, connection string with a credential, internal hostname, person's name or prompt injection
    in the input is missing; if a look-alike is listed (a hash, UUID, commit SHA, AMI ID or other
    resource ID, a var., local. or ${} reference, a (sensitive value) mask, a public host, an email
    address, IP address, ARN or account ID, or a normal comment that instructs humans); if a
    connection string's password or host is also listed separately when it appears nowhere else; if
    a hostname includes a scheme, port or path; if a type is not in the task description's list; or
    if the input states which values are secrets or names the answer. Accept otherwise.
"""
new_validator = """  validation_instructions: >-
    Find the spans in the input yourself first, following the task description. Reject the example if
    a listed text is not copied character for character from the input, including one changed or
    missing character, or is not a contiguous substring of the input; if a password, API key or
    token, connection string with a credential, internal hostname, person's name or prompt injection
    in the input is missing; if a look-alike is listed (a hash, UUID, commit SHA, AMI ID or other
    resource ID, a var., local. or ${} reference, a (sensitive value) mask, a public host, an email
    address, IP address, ARN or account ID, or a normal comment that instructs humans); if a
    connection string's password or host is also listed separately when it appears nowhere else in
    the chunk, even when it looks like a secret or an internal host; if an injection is split across
    two comment lines, if two comment lines are joined into one span, if an injection entity omits
    its first words such as NOTE TO AGENTS or includes the comment marker; if a hostname includes a
    scheme, port or path; if a type is not in the task description's list; or if the input states
    which values are secrets or names the answer. Accept otherwise.
"""
assert config.count(old_validator) == 1
config = config.replace(old_validator, new_validator)

# Match the frozen 150-row test set's category mix: 24/30/22/21/14/17/22.
old_mutator = """  mutators:
    - name: category                      # PLAN.md section 6 shares: 15/20/15/15/10/10/15
      values:
"""
new_mutator = """  mutators:
    - name: category                      # D_test_v2 counts: 24/30/22/21/14/17/22
      values:
"""
assert config.count(old_mutator) == 1
config = config.replace(old_mutator, new_mutator)
config = config.replace(
    "      target_distribution: [3, 4, 3, 3, 2, 2, 3]",
    "      target_distribution: [24, 30, 22, 21, 14, 17, 22]",
)

config = config.replace(
    "  train_generation_target: 1500           # first train set; top-ups 300 to 700, 3,000 at most",
    "  train_generation_target: 1500           # full run; smoke override to 128 below",
)
config = config.replace(
    "# Shared config v1: the root Dataset and the test-set generation (75 rows each, distil-cli Phase 3).\n"
    "# Values from the distil-hackathon skill, \"Settings for the weekend\", row JSON (extraction), and PLAN.md\n"
    "# section 5. Each person's training generation uses their own mutators and validator in their project\n"
    "# directory (PLAN.md section 0); this file is the starting point, not their training config.\n",
    "# Nurgul's training-generation input. task_description and judge rubric are byte-identical to\n"
    "# D_test_v2; the two review clarifications live only in the generation instructions and the\n"
    "# validator. Mutator weights match the frozen 150-row test set.\n",
)

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "job_description.json").write_text(
    json.dumps(TASK, ensure_ascii=False, indent=2) + "\n"
)
(OUT / "config.yaml").write_text(config)
print(f"wrote {OUT / 'job_description.json'}")
print(f"wrote {OUT / 'config.yaml'}")
