# model/

Everything needed to run our fine-tuned distil labs model offline on a laptop.

## Where these files come from

From the official distil labs hackathon repo, https://github.com/distil-labs/hackathon, commit `fd8cb8a`, unmodified. That repo has no LICENSE file; the organizers provide these files for use at the hackathon.

| Here | Upstream | What it does |
|---|---|---|
| `tools/merge.py` | `examples/tools/merge.py` | Merges the trained LoRA adapter into its base model so llama.cpp can convert it to GGUF |
| `tools/score_local.py` | `examples/tools/score_local.py` | Scores the locally served model on a Dataset's test set and times it |
| `../.agents/skills/distil-hackathon/SKILL.md` | `hackathon.md` | The weekend skill: settings, steps, local inference. `just skills-link` links it into `.claude/skills/` for Claude Code |

We don't copy their other files. Their 9 example Datasets are format references only: to read them, clone the repo **outside** this one, e.g. `git clone https://github.com/distil-labs/hackathon ~/distil-hackathon`. The closest to our task is `examples/pii-extraction/`.

## Running the model locally

Install llama.cpp with `bash scripts/setup/install-tools-macos.sh` (prebuilt release `b11669`, checksum-verified) instead of `brew install llama.cpp`: on macOS 14 Homebrew compiles from source for hours.

Follow the skill's section "Run it on the laptop, fast", with three changes:

- Run the commands from `model/`, not from the repo root. The downloads, the merged model, the GGUF files, `llama.cpp-src/` and the model `.venv` (torch etc.) then stay here, separate from the app's environment. All of them are gitignored.
- Where the skill says `examples/tools/`, use `tools/`.
- Where the skill says `python3 -m venv .venv`, use `uv venv --python 3.12 --seed .venv`. The skill was tested
  on Python 3.12, and the Mac's default `python3` is 3.15. `--seed` adds pip, so `.venv/bin/pip install …`
  works as written.
