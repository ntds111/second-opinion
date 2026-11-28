# Big Berlin Hack 2026 — Hackathon Brief

> **For agents and teammates.** The organizer facts below were copied from the event platform on Thu 2026-11-26.
> Blocks marked **Note** are our own reading, not organizer facts.
> If this file conflicts with what organizers say on site or on Discord, the organizers win, so update this file.
> Anything the organizers marked "SUBJECT TO CHANGE" may still change.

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

### 1. Open Innovation
- **Prize:** qualification for the final
- "Use the cutting-edge technology provided by our partners to build a product of your choice, and you might just leave with your startup's next MVP."

### 2. Almedia: "Run Freecash for a Night" (⚠️ SUBJECT TO CHANGE)
- **Prize:** Ray-Ban Meta AI Glasses · **Channel:** `#almedia`

**The problem.** Freecash sits between players and game advertisers. Advertisers pay only when a player reaches a real milestone in their game, and Freecash passes most of that payment on to the player as a reward. Every second, Freecash must decide which games each player sees and how much to offer, without yet knowing whether past decisions paid off. The paying milestone arrives hours or days later, and most players never reach it. Budgets run out, games go viral and payouts change. Getting this right keeps both sides coming back.

**Your goal.** Build a **decision service** that connects to Almedia's live simulated marketplace. For every arriving player it returns **which offers to show and the reward for each, within 50 ms**. It runs from **Saturday afternoon until the Sunday 14:00 deadline**, with time sped up.

**Why this is hard**
- **There is no dataset to fit.** Player preferences, how much a reward moves a player, and advertiser payouts are all hidden. You learn only by acting, and every mistake costs points that stay on the board.
- **Feedback is delayed and mostly missing.** A payout arrives hours of sim time after the decision, or never. You keep deciding before you know whether you were right.
- **The market changes overnight.** Organizers trigger live events, for example a budget running out at 23:00, a game going viral, or a payout dropping 40%. Anything tuned to Saturday breaks.
- **Each decision has a 50 ms budget.** One LLM call per player is too slow and too expensive, so the intelligence has to be in how the strategy is built, not in each request.
- **All teams share one market.** Advertiser budgets are split across all teams, so the best strategy depends on what the others do.

**Provided:** API docs, a sandbox copy of the simulator with different settings to practise on, a random-strategy baseline already on the leaderboard, a live leaderboard, and Almedia engineers on site and on Discord all weekend.

**Judging**
- **60%:** final profit on the leaderboard, with a penalty for players who leave because they were underpaid or shown irrelevant games
- **25%:** engineering, meaning service reliability over 20 hours and how the strategy adapted to each market event
- **15%:** the write-up, covering what the team learned about the market and why the strategy works

### 3. Arbio: "From Guest Problem to Fixed"
- **Prize:** PlayStation 5 (max. 4) or cash equivalent · **Channel:** `#arbio` · **Contact:** Namanh Bui Vu (Product Engineer, Arbio)

**Challenge.** Arbio rents out hundreds of furnished apartments across Europe to travellers and business guests. Guests write in when something is wrong. Many problems are simple and should be solved right away without a person. Others are not, and a person has to take over. That person reads the whole conversation, decides which tickets are needed, writes them, sends them to the teams who do the work (cleaning, maintenance, the local team on the ground), and then tracks all of them. This is slow, and the guest is still sitting in the apartment waiting.

**Goal: three layers. Do one, two, or all three.**
1. **Solve the guest problem without a person.** Voice or chat that handles the case end to end instead of only answering questions.
2. **Help the person who takes over.** A widget that listens to the conversation while it is still going, suggests what to say, looks things up, and gives in-the-moment tips, so the guest-communication team answers better and faster.
3. **Manage everything behind the problem.** A ticketing system that knows which team still has work to do, updates its own tickets when something new happens, and makes ownership obvious at every step.

**UX counts as much as functionality.**

**Why this is hard**
- Arbio's data is good (apartments, reservations). What is missing is the knowledge of what to do in a case: which steps, which team, when to escalate, what to tell the guest. That knowledge lives in people's heads, so a system can know everything about a case and still not know the next move. **Building that knowledge is part of the work.** It can be an ontology, a rule set, a playbook, or whatever fits.
- Tickets pile up and differ in scope. Some belong to one reservation, some to the apartment, and some span several. Things change while a ticket is open, and the ticket must change with them. The guest should know what is going on without hearing more than they need.

**Provided:** mock data on units and reservations in the shape of Arbio's real data, plus example cases. **The rules for what to do are not included; those are yours to build.** Mentors who handle these cases every day are on site, and there is a Discord channel.

**Judging:** technical complexity, user experience, creativity, and how well it actually works ("would we use it on Monday").

### 4. Cortea: fraud investigation
- Cortea is an AI-native audit platform.
- **Prize:** "We Cooked, You Didn't Cook the Books": a fancy dinner on Cortea, an evening with the founders and engineers for the winning team · **Channel:** `#cortea`

**One-liner:** Find who's behind the fraud, prove it, and get there with fewer sample requests.

**The problem.** Fraud starts with people: a reason to cheat, an opportunity, and a way to justify it. Some cases are a few fake expenses; others are a much bigger scheme. AI can flag suspicious numbers, but an auditor needs to know who is responsible and what the evidence actually proves. Accusing the wrong person is not a small mistake.

**Goal.** Build an **interactive investigation tool** an auditor can use to:
- **Identify the people involved:** who is committing fraud, who isn't, and how severe each case is.
- **Investigate and prove it:** search the records, follow leads, and inspect the evidence behind each accusation. Don't confuse suspicion with proof; **unsupported accusations count against you.**
- **Find more with fewer requests:** choose which samples to request next instead of asking for everything.

Cortea wants a working tool they can explore, not just a list of answers. Any stack is fine.

**Why this is hard:** connecting people to transactions and messy documents, separating fraud from innocent anomalies, and choosing which lead is worth another sample request.

**Provided (planned):** synthetic transaction data and company records, supporting documents through a **sample-request API**, documentation, and audit and engineering support from Cortea.

**Judging**
- **40%:** detection, severity and evidence. How many of the responsible people you identify, how well you assess severity, and whether the evidence holds up. **Wrongly accusing innocent people counts against you.**
- **25%:** sampling efficiency. How much you uncover and how many sample requests it takes.
- **20%:** the interactive tool and presentation. A working tool an auditor can use to investigate, inspect sources and understand results, shown clearly in a live presentation.
- **15%:** creativity and wow factor. An original approach that makes the investigation more useful or compelling.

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

### 6. F13
- **Prize:** €2,500 · **Channel:** `#f13`
- No brief has been published yet. Ask in `#f13`.

### 7. Qontext: "Brand as Software"
- Qontext describes itself as the context repository for the AI-native company.
- **Prize:** 2 g of gold per team member, plus a private art exhibition tour followed by dinner with the Qontext team (trip to Berlin included for those living outside Berlin)
- **Channel:** `#qontext` (also on site and on Slack) · **Contacts:** Luis Limper; Nikita Kowalski (Co-founder and CPTO, Qontext)

**One-liner:** Build the home for a company's brand and design system: the one place every agent reads before making anything the outside world will see, so that everything feels unmistakably like that company.

**The problem.** When anyone can produce more, taste becomes the differentiator: a clear point of view that carries through every product, presentation, image and word. Today that taste often lives in people's heads or is not documented at all. That leaves them choosing between reviewing everything and watching the brand drift. A great system carries their judgment into the everyday 80% of work, so the whole company can create with quality and coherence. That frees builders to take the remaining 20% from good to great and make the moments that matter extraordinary.

**Goal.** Build a platform that turns a company's brand into a living system that people can shape and agents can put to work. It should cover **three core areas**:
1. **A home for the brand:** a workspace to manage logos, colors, typography, imagery, tone of voice, exemplary work and more. It should capture both the assets and the guidance that helps agents use them.
2. **Onboarding:** a delightful, proactive, agent-driven experience that gets users to a strong, usable brand and design system, however much material they start with and however disorganized it is.
3. **The brand in action:** make the system available wherever agents create. Decide how to deliver the right context (MCP, APIs, skills, or another approach) and how to check outputs, correct mistakes, and interact with and extend the system. **Demonstrate at least one concrete use case that produces work unmistakably belonging to the company.**

**Why this is hard**
- **Codifying taste.** Existing materials mix intentional brand decisions with shortcuts and mistakes. The system must work out what should carry forward and translate it into precise design instructions, from typographic hierarchy to animation easing. Agents have to infer and articulate a design language that users without design expertise may not know or be able to supply.
- **Verifying quality.** Fonts and color codes can be checked precisely. Tone of voice, visual coherence and whether something feels right need judgment. How do you evaluate outputs reliably and recognize when a human needs to step in?
- **Balancing flexibility and structure.** The data model must work for both a two-person startup and an enterprise with a complex brand. It should leave room for sophisticated creative choices while giving teams with no design expertise enough structure to reach a strong result.

**Provided:** contacts on site, on Slack and on Discord, plus good vibes.

**Judging:** technical execution 30%, creativity and wow factor 30%, relevance to the brief 20%, taste 20%, vibes 10%. (These are the published figures; they add up to 110%.)

### 8. Reonic
- **Prize:** €2,500 · **Channel:** `#reonic`
- No brief has been published yet. Ask in `#reonic`.

---

## Side challenges (5); teams from any track can enter

### Vonage: "Lock It Down with 2FA"
- **Prize:** Divoom MiniToo Retro Pixel Bluetooth, plus $100 in Vonage API credits · **Channel:** `#vonage`
- Add a working two-factor authentication (2FA) flow to your app using one or more Vonage APIs. The 2FA must verify a user's identity beyond just a password. It needs four parts:
  1. **Trigger:** something that starts the 2FA flow (e.g. login, checkout, account change)
  2. **Delivery:** the OTP or verification is sent to the user via a Vonage API
  3. **Verification:** your app checks the code the user enters
  4. **Result:** access is granted or denied based on the outcome

### Gradium: "Best use of voice with Gradium"
- **Prize:** €500 (gift voucher or cash, to be finalized), 1,000,000 Gradium credits, and a fast-track to the Gradium for Startups program ($2,000 value) · **Channel:** `#gradium`
- Integrate **Gradium's realtime voice API** into your project: a voice agent, a voice for a game character, or an app that listens and talks back. Teams from any track can enter.
- **Join the Gradium Discord to claim 100,000 free Gradium credits** and to get the full challenge guide.

### Tavily: "Best use of Tavily"
- **Channel:** `#tavily`. No further details have been published.

### Aikido: "Most Secure Build"
- **Prize:** €1,000 · **Channel:** `#aikido`
- "Secure everything devs build, ship and run. Secure your code, cloud, and runtime in one central system. Find and fix vulnerabilities automatically."
- **To enter:** take a **screenshot of your Aikido security report** that clearly shows the **number and categories of issues**, and submit it in the submission form.

### ClickHouse: "Best Build on ClickHouse"
- **Prize:** Fulham FC shirts, $1,000 in ClickHouse credits for the team, and a €500 Amazon gift card · **Channel:** `#clickhouse`
- **Contact:** Daniel Phiri (Senior Developer Advocate, ClickHouse)
- "ClickHouse helps teams build, observe, and secure apps and AI agents with real-time data at scale."

---



## Our team

Two people. Neither has trained or evaluated an LLM before, and both want to learn it.

- **Nurgul:** data engineer. AWS, OpenTofu and Terraform, GitHub Actions, Python and SQL, data quality and testing.
- **Shashwat:** platform and DevOps engineer. Terraform, Kubernetes, Helm, Prometheus and Grafana, CI/CD, AWS and GCP.
- **Track decision:** **Distil Labs: "Going Offline"**.
- **Side-challenge goals:** **Aikido "Most Secure Build"**, Vonage 2FA, ClickHouse.

---

## Our project: tofu-redact

> A two-minute read for the team. The full plan is in [PLAN.md](PLAN.md).

**Problem.** Every infrastructure migration starts with `terraform state pull`. That one command puts the client's plaintext secrets on the consultant's laptop (state stores even `sensitive` values in plaintext), next to tfvars, CI logs and tickets with pasted plan output, right in the folder their AI coding agent reads. Files from outside can also hide prompt injections aimed at that agent (an emerging risk, not yet seen exploited in Terraform). The same leak happens in CI, when plan output gets pasted into PR comments and Slack.

**Why existing tools aren't enough.** Regex tools like tfmask and Betterleaks catch secrets with a fixed shape (`AKIA...` keys, `password = ...`). They miss secrets that only context reveals: a password inside an error message, an internal hostname, a password with an unusual variable name. They can't spot a reworded instruction to an AI agent. They also wrongly mask harmless look-alikes like hashes and IDs.

**Our solution.** `tofu-redact scan ./engagement/`, run **offline** after the state pull and before the AI agent opens the folder. The agent only gets the redacted copy.
1. Regex, Betterleaks, the state's sensitive attributes and a hidden-Unicode check catch the obvious secrets.
2. Our small AI model (≤ 4B, trained with distil labs, quantized and running on the laptop) catches the context-dependent ones and reworded prompt injections.
3. Secrets become placeholders like `[PASSWORD_1]`, internal hosts become stable pseudonyms like `db-host-1`, injections are masked.
4. The map of originals stays local and encrypted. Revealing a value needs a Vonage phone code. Stats go to a local ClickHouse.
5. The same tool runs in CI on plan output before it's posted to a PR (GitHub Action).

Demo: "Consultant, day 1 of a migration", in PLAN.md section 11.

**How we win.** Two tables on our submitted test set (100–150 rows).
1. **The official one (40% of judging): lift.** It compares the base model, our student and the GLM 5.3 teacher, scored by the platform. Next to it goes the quantized model's score on our laptop, with its size and speed.
2. **The product one.** It compares regex alone, Betterleaks, the untrained model, our trained model, regex plus model, and a big cloud model (Gemini). The goal: regex plus model leaks clearly less, with few false alarms, and our small offline model holds up against Gemini.

The distil labs briefing and skill decide how we train and measure (PLAN.md, top).

**Partner technologies (need 4, each doing real work)**
| Partner | Job in tofu-redact | Owner |
|---|---|---|
| distil labs | Trains the small offline model | Shashwat |
| Google Gemini | Cloud model column in the results table, and drafts synthetic seed examples that a person checks. Sees synthetic data only and is never in the redaction path. | Nurgul (eval), Shashwat (seeds) |
| ClickHouse | Redaction stats and audit trail: what was found, which category, and when an original was revealed | Nurgul |
| Vonage | Phone-code check before revealing an original value (`tofu-redact reveal`, in the CLI) | Shashwat |
| Google Cloud | Secret Manager holds our API keys (Vonage, Gemini). The GitHub Action reads them through Workload Identity Federation, so there are no long-lived keys in GitHub. Original secret values stay local and never go to the cloud. | Shashwat |
| Aikido | Security scan for "Most Secure Build". **Counts only if organizers confirm.** | Shashwat |

Considered and dropped: Cortea (financial fraud audit, no general API, would just be a logo), F13 (no brief yet), Tavily and Gradium (web search and voice don't fit an offline CI tool).

**Scope for two people.** No web UI. The UI is the terminal and the GitHub PR comment, which suits a CI tool anyway. The error view becomes a Markdown report written by the eval script. Qontext is out.

**Who does what.** Each person owns one ML stage to learn in depth, plus the engineering work that matches their background. Most of training is waiting for distil labs, so Shashwat builds in that time.

| Person | ML stage | Engineering |
|---|---|---|
| **Shashwat** | **Training:** the distil-cli project `model/tofu-redact-detector/` (run log `log.md`), `job_description.json`, `config.yaml`, 3 seed rows, teacher rounds, generation, training 4B + 2B, merge → GGUF → Q4_K_M → `llama-server` | `detect.py` (local `llama-server` client), OpenTofu demo in `infra/`, GitHub Action, Vonage reveal, Google Cloud Secret Manager, Aikido scan |
| **Nurgul** | **Evaluation:** the test set (100–150 rows, distil-cli Phase 3, frozen to `data/test.jsonl`), `eval/lift.md` (platform + quantized `score_local.py`), `eval/run_eval.py`, Gemini baseline, results table, error report | CLI, chunker, regex and Betterleaks, redaction, ClickHouse stats, tests, README |

**Keeping the test honest** (PLAN.md hard rule 4)
- Nurgul owns the test set. It goes only into the Dataset's test split, never into `train.jsonl`, seeds, the generation prompt, mutators or the validator.
- We review 15–20 test rows together, as the skill requires. After the freeze, rows change only to fix a wrong label, logged in `log.md`.
- Agents follow the same rule: no prompt holds test rows while it writes training data.

**Learning together**
- **Kickoff, 30 min:** read the distil labs skill together (`distil-hackathon`), and agree on the types (`PASSWORD`, `INTERNAL_HOST`, ...), the JSON output format and `use-case.md`.
- **Teacher rounds:** read the teacher's wrong answers together and agree the prompt fix, then freeze.
- **Error analysis after each training:** go through the platform's failure logs and `eval/errors.md` together and pick the one change for the next iteration.

**Milestones.** We work in parallel and meet at each milestone. A milestone is done only when its artifact is on `main`. If one slips, take its fallback and move on.

| # | Target time | Done when this artifact exists | Owner | Fallback if late |
|---|---|---|---|---|
Re-timed Sat 28 Nov, 17:15, after the distil labs briefing. The 13:00 and 17:00 targets had slipped. Job times are from the skill: teacher round about 5 min, generating 1,500 rows 5–25 min, training about 50 min for 4B, 1–1.5 h per iteration.

| # | Target time | Done when this artifact exists | Owner | Fallback if late |
|---|---|---|---|---|
| **M0** | Sat 18:00 | Skill setup done for both (`distil auth`, `distil skill install`, credits, `brew install llama.cpp`). `data/labels.md` and `use-case.md` agreed. Open questions asked before the organizers' one-on-ones end at 18:00 | Both | — |
| **M1** | Sat 20:00 | Root Dataset uploaded. Test set built (100–150 rows, 15–20 reviewed together). Teacher rounds done. **Prompt and test set frozen** (`data/test.jsonl`). 128-row smoke checked, 1,500 rows generated, **4B + 2B training submitted**. All ids and prices in `log.md` | Shashwat (Dataset, training), Nurgul (test set) | Freeze after the best teacher round so far; skip round 3 |
| **M2** | Sat 21:00 | `tofu-redact scan` on the demo engagement folder (and `tofu plan \| tofu-redact`) works end to end with Wi-Fi off, using the **base** model on local `llama-server`. First rows in `eval/results.md`: regex only, Betterleaks only, base model | Nurgul (CLI, eval), Shashwat (`detect.py`, llama-server) | Regex only end to end; the model step comes later |
| **M3** | Sun 00:00 | Iteration 1 trained. **Laptop dry run**: merge → GGUF → Q4_K_M → `llama-server`, `score_local.py` on the quantized model. First `eval/lift.md`. `eval/results.md` with all columns plus `eval/errors.md`. **Iteration-2 top-up (300–700 rows, one change) started before sleeping** | Nurgul (lift, eval), Shashwat (model) | Results with iteration 1 only |
| **M3b** | Sun 10:00 | Last training finished (iterations 3–4 Sunday morning if they help). Smallest student within noise of the best picked, quantized and swapped in. Final `eval/lift.md` with the quantized score and hardware line | Shashwat (model), Nurgul (lift) | Ship the best model so far |
| **M4** | **Sun 11:00, feature freeze** | GitHub Action runs green on a demo PR and posts the redacted plan. Vonage reveal works. ClickHouse stats query works. Aikido screenshot saved. | Shashwat (Action, Vonage, Aikido), Nurgul (ClickHouse) | Cut in this order: Google Cloud, Vonage, ClickHouse. Never cut the lift or results table. |
| **M5** | Sun 12:30 | 2-minute video uploaded (script: PLAN.md section 11). README complete: pitch, architecture, setup, results, partner tech, API docs, hardware | Nurgul (README, narration), Shashwat (screen recording) | One continuous take, no editing |
| **M6** | **Sun 13:30** | Submitted: form, video link, repo link, **test set**, **hardware**, Aikido screenshot, competition opt-in. Repo checked for secrets and `.env.example` complete. | Shashwat (form), Nurgul (repo check) | — |
| — | Sun 14:00 | Hard deadline. Nothing counts after it. | — | — |
| — | Sun 15:30 | Live demos (5-minute pitch if we're a finalist) | Both | — |

**What can run in parallel**
- Before M1: Shashwat writes `job_description.json`, `config.yaml` and the 3 seeds and uploads the root Dataset, while Nurgul builds the test set. **The teacher rounds need the test set**, so the test set comes first (skill order: root Dataset → test set → teacher rounds → smoke → generate → train).
- While training runs (M1 to M3): Nurgul builds the CLI, regex, redaction and eval script. Shashwat builds `detect.py` against the base model on `llama-server`, then the OpenTofu demo and GitHub Action. Start long jobs before breaks.
- Overnight (M3 to M4): Shashwat does Vonage, Google Cloud and Aikido. Nurgul does ClickHouse and the README.

**Rules.** Fake data only, no real secrets, nothing committed with keys.

---

## Open questions (resolve on site or on Discord, then update this file)

- [ ] The full **Resources** list of partner technologies. Which ones count toward the 4? Does Aikido count (it did not in April)? Do track partners count (distil labs, the Qontext MCP, the F13 API, the Reonic API)?
- [ ] Google DeepMind: is it the same temporary Tier-3 account per person as in April (see Partners)? How big is the finalist "DeepMind credits" prize?
- [ ] The Slack link (several track briefs mention Slack).
- [ ] The F13 and Reonic briefs.
- [ ] Cortea: sample-request API docs, and how evidence is scored.
- [ ] Is the "competition opt-in" (Sun 14:00) a separate step from the project submission form?
- [ ] Is Google Gemini on the Resources list? Our 4 partners without Aikido are distil labs, Gemini, ClickHouse and Vonage.
- [ ] Read the full Resources list for any partner that fits tofu-redact better.
- [ ] Google Cloud is now listed as a tool alongside Gemini (told to us on site, Sat 28 Nov). Do Gemini and Google Cloud count as **two** partners or one? How do we get credits?
- [ ] Ask in `#qontext` whether teams outside the Qontext track can use its API or MCP.
- [ ] Ask in `#f13` what F13 provides.
- [ ] **Deadline conflict:** the distil labs briefing (Sat 28 Nov) gave "about Sun 19:30" from the on-screen countdown; the main hackathon deadline is Sun 14:00. Confirm with the organizers. Until then, plan for **14:00**.
- [ ] distil labs says "start from the official repo `distil-labs/hackathon`". Is it fine to run its `hackathon.md` flow in a separate clone and keep our app in this repo?

---

## Notes (our reading, not organizer facts)

- **Work backwards from Sun 14:00.** Freeze features around 11:00, record the 2-min video by about 12:30, and submit by 13:30. The video, README and docs are mandatory; a great demo without them fails.
- **Stage 1 rewards creativity, technical complexity and partner tech.** The track brief decides the track winner. Optimize for both.
- **Pick at least 4 partner technologies on day 1**, and make each one carry real weight in the product rather than serve as a logo. Document them in the README, since the jury checks.
- **The repo will be public.** Never commit secrets (use `.env` plus `.env.example`). Keep the repo clean in Aikido from the first commit so the "Most Secure Build" screenshot looks good.
- **Distil Labs:** start the first training run early on Saturday (organizer advice). Keep a held-out test set and an eval script that compares the base model, the fine-tuned model and a cloud model.
- **Almedia:** the service must stay up about 20 h (Sat afternoon to Sun 14:00). Host it somewhere that never sleeps, not on a laptop, and log every decision for the write-up.
