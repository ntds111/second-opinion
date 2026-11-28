# Big Berlin Hack 2026 — Hackathon Brief

> **For agents and teammates.** The organizer facts below were copied from the event platform on Thu 2026-11-26.
> Blocks marked **Note** are our own reading, not organizer facts.
> If this file conflicts with what organizers say on site or on Discord, the organizers win, so update this file.
> Anything the organizers marked "SUBJECT TO CHANGE" may still change.
>
> **Event facts only.** Our team, project, plan and timeline are in [PLAN.md](PLAN.md).

## TL;DR

| | |
|---|---|
| Event | Big Berlin Hack 2026, organized by **{Tech: Europe}** and hosted by **CODE University** ("The university for the digital pioneers of tomorrow") at **The Delta Campus**, Berlin (Donaustraße 44 per the April edition; the Luma pin matches). Official page: <https://hackathons.techeurope.io/events/big-berlin-hack-350-builders-from-all-over-europe> |
| Event window | **Sat 28 Nov 2026 10:00 to Sun 29 Nov 2026 19:00** (Europe/Berlin, CET = UTC+1) |
| **Hard deadline** | **Sun 29 Nov 2026, 14:00 CET** (submission and competition opt-in) |
| Live demos | Sun 15:30; award ceremony 16:30 |
| Team size | max. 5 people |
| Must use | **At least 4 partner technologies** from the platform's "Resources" list |
| Code | Created new at the hackathon; **boilerplates allowed** |
| Submit | 2-min video demo, plus a **public** GitHub repo (full source, README with setup, docs of every API/framework/tool used, technical docs) |
| Finals | 8 finalists (1 Open Innovation + 7 track winners), each gives a 5-min live pitch, then the jury picks the top 3 |

Machine-readable times: start `2026-11-28T10:00:00+01:00`, **deadline `2026-11-29T14:00:00+01:00`**, end `2026-11-29T19:00:00+01:00`.

---

## Schedule

**Sat 28 Nov**
- 10:00 Doors open and networking
- 10:45 Opening and matchmaking
- 13:00 Lunch
- 16:00–17:30 *Side event:* blitz chess tournament, Kitchen, Floor 1 (CODE). Prize: LEGO Star Wars TIE Interceptor (UCS set 75382). 32 places; sign up by checking in at the venue.
- 18:00 Espresso martinis and mulled wine (1.OG kitchen)
- 19:00 Pizza

**Sun 29 Nov**
- **14:00 Competition opt-in deadline and lunch (DEADLINE)**
- 15:30 Live demos
- 16:30 Award ceremony

---

## Rules and submission

### Requirements
- Submit the project by **Sun 14:00**.
- Teams have at most 5 people.
- Use at least **4 partner technologies** (listed under "Resources" on the event platform).
- Create the project new at this hackathon. Boilerplates are allowed.

### What must be submitted
**Project presentation**
- A 2-minute video demo (Loom or equivalent)
- A detailed explanation of the solution
- A live walkthrough of the key features

**Open-source repository**
- A public GitHub repository with the full source code
- A comprehensive README with setup and installation steps
- Documentation of all APIs, frameworks and tools used
- Enough technical documentation for a thorough jury evaluation

### FAQ (organizer answers)
- *What exactly needs to be submitted?* A 2-minute video demo (e.g. Loom) and a public GitHub repository with source code, README, documentation and setup instructions.
- *Do we have to use the partner technologies?* Yes. You must use at least 4 of the provided partner technologies, listed under Resources.

### Competition mode
**Stage 1: Pre-selection**
- Build anything aligned with your vision. The topic is entirely free.
- 8 finalist teams advance: 1 Open Innovation winner and 7 track winners.
- Judged on **creativity and technical complexity**, with a **bonus for using partner tech**.

**Stage 2: Finalist stage**
- All finalists present live to the jury and the audience, with **5 minutes per team**.
- The jury selects the top 3 winners, who get the finalist-stage prizes.

### Finalist-stage prizes
| Place | Prize |
|---|---|
| 1st | €10,000 and Google DeepMind credits |
| 2nd | Google DeepMind credits |
| 3rd | Google DeepMind credits |

The credit amounts are not published yet (the page shows "0 $").

---

## Tracks (8)

There are 8 tracks. Each track winner becomes a finalist. Every partner has a Discord channel (`#<partner>`).

Only **our track (5)** is kept here. The other tracks (Open Innovation, Almedia, Arbio, Cortea, F13, Qontext, Reonic) and the Gradium and Tavily side challenges were removed on Sat 28 Nov; git history has them.

### 5. Distil Labs: "Going Offline"
- **Prize:** €2,500 · **Channel:** `#distil-labs` (also Slack)

**One-liner:** Build an AI app that works with no internet. Fine-tune a small model with distil labs and run it on your own laptop (or phone).

**The problem.** Most AI apps send every request to a big cloud LLM. Your data leaves the device, every call costs money, and nothing works when the connection drops. For focused tasks (sorting, labeling, extracting, following commands), a small model trained for the job is often as accurate as a big one and small enough to run on your own machine.

**Goal.** Pick one job your app needs a model for. Define what the model must do, write a few examples, and fine-tune a small model with distil labs. Build an app around it that runs locally, and **show that your model holds up against a big cloud model on your task.**

**Example ideas:** an inbox sorter that labels email as it arrives; voice commands for your laptop; a redactor that masks names and personal details in documents; a bank-transaction categorizer; field notes to structured reports with no signal; action items from meeting transcripts; a scam-message filter on your phone; plain English to shell commands.

**How it works**
1. Sign up for distil labs and get **$200 in free credits** (no card needed). They can top up credits if you run out.
2. Describe your task and write a small set of examples. A few dozen is enough to start.
3. distil labs uses a large teacher model to create more training data, then fine-tunes a small model for your task.
4. Download your model and run it on your machine. The quickstart shows how.

**Why this is hard**
- **Define the task before you train:** clear inputs, expected outputs and a **held-out test set**, all within a few hours.
- **Pick the right model size.** Models around **350M** handle classification and can run on a phone. Voice and longer answers need around **4B**, which is slow on most laptops. If your laptop can't handle it, host the model on distil labs during the hack.
- **Plan around training time. Start the first training run early on Saturday** and build the app while it trains.

**Provided:** distil labs credits ($200 free on signup, no card); a `hackathon.md` quickstart from task to a model running on your laptop; the example apps above as starting points; starter datasets for teams without their own data; distil labs engineers on site and on Slack all weekend.

**To enter:** train your model with distil labs and use it in your demo. **Show how your model does against the base model on a few held-out examples.**

**Judging**
- **40%:** technical execution, meaning a working demo plus a **measured improvement over the base model on held-out examples**
- **30%:** real-world usefulness
- **30%:** creativity
- **Bonus:** vibes

#### Organizer briefing (on site, Sat 28 Nov). Where it differs from the brief above, this wins.

**Hard rules**
1. **Start from the official repo** `github.com/distil-labs/hackathon` (also at distillabs.ai/hackathon). Claude Code loads its `hackathon.md` automatically: say "Let's start." On Codex or Cursor, say "Read hackathon.md and follow it."
2. **Use the `hackathon.md` flow, not `onboarding.md`.** It has pre-tuned settings (32 parallel jobs, slow checks skipped) and is timed for 4–6 iterations in 1.5 days.
3. **Data is optional.** Describe the use case and give 3 examples. The agent builds the test set, generates synthetic rows and trains 2 model sizes at once.
4. **Teacher: GLM 5.3** (fastest). Anthropic models can't be distilled for licensing reasons, so teachers are open models (GLM, Kimi).
5. **Train only on the distil labs platform.** No own GPUs or clusters.
6. **Budget: $200** ($50 at signup plus a $150 hackathon top-up). Ask the organizers for more. A run that runs out of credits mid-way still finishes.
7. **The final model runs offline on our own device** (laptop or smaller), using the included `merge.py`, `agent_loop.py` and `score_local.py`. Cloud inference is only for prototyping.
8. **Student ≤ 4B parameters.** State the hardware in the submission.
9. **Submit the test set.** Lift is measured on it against the base model.
10. **Build a real application**, not just a model.
11. **Keep thinking consistent.** Thinking at inference requires training teacher and student with thinking on.

**Judging (replaces the list above)**
- **Lift, 40%:** fine-tuned model vs base model on our submitted test set.
- **Usefulness, 30%:** a real-world application.
- **Creativity, 30%:** how unusual the idea is.
- Smaller hardware scores higher; phones and watches are allowed. Comparing against a model trained on another platform is welcome.

**How the platform works**
- The core is synthetic data generation: a big teacher generates training data and a small student is fine-tuned on it. No real dataset is needed.
- Text-to-text only. It can train on images we supply but doesn't generate them. No audio, STT or TTS.
- No UI. Driven from Claude or Codex through a CLI and skills.
- **Inputs:** a use case, optional train/test data (the agent splits it), a job description (our system prompt), and a config (teacher, student, number of LLM calls, learning rate, epochs). A smoke-test command generates a few examples for the agent to review before the full run.
- **Mutators** create variety: lists of variations combined as a Cartesian product. They start from the real data distribution and are adjusted based on the student's errors.
- **Validators** clean and filter the data; most generated data gets thrown out. Clean data is why students often beat the teacher.
- **Improve the model by changing the data mix, not by training longer.**

**Real data**
- Raw real data (e.g. logs) is noisy: use it as a seed, not as training data.
- A hand-cleaned dataset can be uploaded and trained on directly.
- The JSON can be downloaded at every step, edited (add real examples or pseudo-labels) and uploaded again.

**Eval loop**
- The platform shows base, student and teacher side by side, with logs of the edge cases where the student fails.
- Fix the job description or the data mix, then retrain.
- A custom LLM-as-judge is possible. For chatbots it checks trajectory and tool calls, not thinking tokens.

**Thinking and quantization**
- A low thinking budget (e.g. ~100 tokens) can be trained to keep latency down. RL with rollouts arrives next week (not for us).
- Training is full precision, and the download is not quantized. The skill helps quantize locally. Expect some accuracy loss, so **measure the quantized model on our own device**.

**Strategy (organizer advice)**
1. Pick a narrow task where small base models fail. That's where lift comes from.
2. Generate data once, then sweep in parallel (parallel jobs are unlimited): sizes (4B / 2B / 0.8B / 0.6B), epochs (2 vs 4), data mixes, mutators.
3. Start at 4B. If it can't do the task, drop the idea; if it can, step down in size.
4. Read the eval logs, fix edge cases, retrain.
5. Quantize the best model and check accuracy on our own device.

**Logistics:** organizers take one-on-one questions today until 18:00 and all day tomorrow (e.g. when mutators copy the teacher's blind spots). Use the **guest Wi-Fi**; it works better than the participant network.

## Side challenges we enter (any track can enter)

### Vonage: "Lock It Down with 2FA"
- **Prize:** Divoom MiniToo Retro Pixel Bluetooth, plus $100 in Vonage API credits · **Channel:** `#vonage`
- Add a working two-factor authentication (2FA) flow to your app using one or more Vonage APIs. The 2FA must verify a user's identity beyond just a password. It needs four parts:
  1. **Trigger:** something that starts the 2FA flow (e.g. login, checkout, account change)
  2. **Delivery:** the OTP or verification is sent to the user via a Vonage API
  3. **Verification:** your app checks the code the user enters
  4. **Result:** access is granted or denied based on the outcome

### Aikido: "Most Secure Build"
- **Prize:** €1,000 · **Channel:** `#aikido`
- "Secure everything devs build, ship and run. Secure your code, cloud, and runtime in one central system. Find and fix vulnerabilities automatically."
- **To enter:** take a **screenshot of your Aikido security report** that clearly shows the **number and categories of issues**, and submit it in the submission form.

### ClickHouse: "Best Build on ClickHouse"
- **Prize:** Fulham FC shirts, $1,000 in ClickHouse credits for the team, and a €500 Amazon gift card · **Channel:** `#clickhouse`
- **Contact:** Daniel Phiri (Senior Developer Advocate, ClickHouse)
- "ClickHouse helps teams build, observe, and secure apps and AI agents with real-time data at scale."

---



## Open questions (resolve on site or on Discord, then update this file)

- [ ] The full **Resources** list of partner technologies. Which ones count toward the 4? Does Aikido count (it did not in April)? Does distil labs, as our track partner, count?
- [ ] Google DeepMind: is it the same temporary Tier-3 account per person as in April (see Partners)? How big is the finalist "DeepMind credits" prize?
- [ ] The Slack link (several track briefs mention Slack).
- [ ] Is the "competition opt-in" (Sun 14:00) a separate step from the project submission form?
- [ ] Is Google Gemini on the Resources list? Our 4 partners without Aikido are distil labs, Gemini, ClickHouse and Vonage.
- [ ] Read the full Resources list for any partner that fits tofu-redact better.
- [ ] Google Cloud is now listed as a tool alongside Gemini (told to us on site, Sat 28 Nov). Do Gemini and Google Cloud count as **two** partners or one? How do we get credits?
- [ ] **Deadline conflict:** the distil labs briefing (Sat 28 Nov) gave "about Sun 19:30" from the on-screen countdown; the main hackathon deadline is Sun 14:00. Confirm with the organizers. Until then, plan for **14:00**.
- [ ] distil labs says "start from the official repo `distil-labs/hackathon`". Is it fine to run its `hackathon.md` flow in a separate clone and keep our app in this repo?
- [ ] **License:** the submission asks for an "open-source repository". Our LICENSE is "all rights reserved" (public, free to view and to judge, no reuse without permission). Is a source-available license accepted, or must it be an open-source (OSI) license?

---

## Notes (our reading, not organizer facts)

- **Work backwards from Sun 14:00.** Freeze features around 11:00, record the 2-min video by about 12:30, and submit by 13:30. The video, README and docs are mandatory; a great demo without them fails.
- **Stage 1 rewards creativity, technical complexity and partner tech.** The track brief decides the track winner. Optimize for both.
- **Pick at least 4 partner technologies on day 1**, and make each one carry real weight in the product rather than serve as a logo. Document them in the README, since the jury checks.
- **The repo will be public.** Never commit secrets (use `.env` plus `.env.example`). Keep the repo clean in Aikido from the first commit so the "Most Secure Build" screenshot looks good.
- **Distil Labs:** start the first training run early on Saturday (organizer advice). Keep a held-out test set and an eval script that compares the base model, the fine-tuned model and a cloud model.
