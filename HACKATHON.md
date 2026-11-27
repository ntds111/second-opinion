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

## Partners and partner tech (from public pages, researched 2026-11-26; not organizer statements for this edition)

Sources: the official track page (above), <https://luma.com/bbh>, and the April 2026 manual of the same organizer, <https://techeurope.notion.site/bigberlinhack>.

- **Partners on the official page:**
  - Technology: **Google DeepMind** ("Frontier AI Models"), **Gradium** ("Real world voice models"), **Tavily** ("Real-time search, extraction, research, and web crawling through a single, secure API"), **Vonage**, **ClickHouse** and **Aikido**.
  - Tracks: Almedia, Arbio, Cortea, Distil Labs, F13, Qontext and Reonic.
  - Hosts: CODE and The Delta Campus.
- **Luma page:** "Participants will receive free credits from all technology providers during the hackathon."
- **Likely pool for the "≥ 4 partner technologies" rule (UNVERIFIED, so ask):** Google DeepMind (Gemini API), Tavily, Gradium, ClickHouse and Vonage. It is unclear whether track-partner tech counts (distil labs, the Qontext MCP, the F13 API, the Reonic API).
- **Precedent from the April 2026 edition:**
  - The rule was "min. 3", and **Aikido was listed as "not eligible" as a partner technology**, although it still had its own prize. Don't count Aikido toward the 4.
  - Google DeepMind handed out **temporary Google accounts on site, one per person**. According to [Google's hackathon guide](https://goo.gle/hackathon-account), each one comes with a **Tier-3 AI Studio project** that has "a very high quota so you tinker with the Google DeepMind models as much as you want":
    - The practical limits are rate limits and a **project spend cap you can raise yourself** at aistudio.google.com/spend. An HTTP 429 means you hit the cap.
    - The key may be used with **any tool**.
    - **Antigravity:** don't use the normal Google sign-in, which only gets free-tier quota. Connect through the account's Cloud project instead.
    - The accounts are **deleted the next day**. API keys pushed to GitHub get revoked, and the account can be closed.
  - Expect a Gemini **API key with very high quota**, not a subscription.
- **Community:** {Tech: Europe} Discord <https://discord.gg/brSqTjJVdh> · Gradium Discord <https://discord.gg/T85yt8kD33> · no public Slack link.

### Track intel (public information, for anticipation only; UNVERIFIED for this edition)
- **F13:** "Visualize anything", i.e. editable, data-accurate vector graphics with an early-access developer API ([tech.eu, 23 Sep 2026](https://tech.eu/2026/09/23/f13-emerges-from-stealth-with-5m-for-vector-graphics-ai/)). A plausible track: turning data into on-brand visuals.
- **Reonic:** software for solar and heat-pump installers, with a public REST API.
  - April 2026 track: "AI Renewable Designer" (PV, battery and heat-pump system design).
  - thinc! Munich (7–8 Nov 2026) used ~1,600 real projects and scored entries on 315 held-out homes ([public repo](https://github.com/botmark5/reonic-ai-designer-public)).
- **Qontext:** a context repository stored as markdown, with an MCP server at `https://api.qontext.ai/mcp` ([docs](https://docs.qontext.ai/interfaces/MCP.md)).
- **Almedia:**
  - "MaxROAS" personalizes rewards by predicted LTV.
  - Their ML job ads mention contextual bandits.
  - Freecash credits an offer only after the advertiser validates it.
- **Arbio:** a company blog describes a planner agent that routes cases to specialist agents. Refunds over €100 need a human.
- **Cortea:** at the {Tech: Europe} hack on 18 Jul 2026, top teams built fraud tools for auditors (a GDPdU accounting dossier, filtering out decoys). The data is likely similar.

---

## Our team

- **Track interest:** Distil Labs (offline AI), Qontext (brand and design), or Open Innovation.
- **Side-challenge goal:** **Aikido "Most Secure Build"**.
- **Looking for:** 2–3 chill builders (ML/agents, or strong UI/design). Pick a track early and ship.
- **Track decision:** **Distil Labs: "Going Offline"** (decided Fri 2026-11-27).
- **Teammates:** _TBD_. Add names, roles and skills here.

---

## Open questions (resolve on site or on Discord, then update this file)

- [ ] The full **Resources** list of partner technologies. Which ones count toward the 4? Does Aikido count (it did not in April)? Do track partners count (distil labs, the Qontext MCP, the F13 API, the Reonic API)?
- [ ] Google DeepMind: is it the same temporary Tier-3 account per person as in April (see Partners)? How big is the finalist "DeepMind credits" prize?
- [ ] The Slack link (several track briefs mention Slack).
- [ ] The F13 and Reonic briefs.
- [ ] Almedia: API docs, sandbox URL, where the 50 ms is measured, and how "players who leave" are penalized.
- [ ] Cortea: sample-request API docs, and how evidence is scored.
- [ ] Arbio: the mock-data format.
- [ ] Is the "competition opt-in" (Sun 14:00) a separate step from the project submission form?

---

## Notes (our reading, not organizer facts)

- **Work backwards from Sun 14:00.** Freeze features around 11:00, record the 2-min video by about 12:30, and submit by 13:30. The video, README and docs are mandatory; a great demo without them fails.
- **Stage 1 rewards creativity, technical complexity and partner tech.** The track brief decides the track winner. Optimize for both.
- **Pick at least 4 partner technologies on day 1**, and make each one carry real weight in the product rather than serve as a logo. Document them in the README, since the jury checks.
- **The repo will be public.** Never commit secrets (use `.env` plus `.env.example`). Keep the repo clean in Aikido from the first commit so the "Most Secure Build" screenshot looks good.
- **Distil Labs:** start the first training run early on Saturday (organizer advice). Keep a held-out test set and an eval script that compares the base model, the fine-tuned model and a cloud model.
- **Almedia:** the service must stay up about 20 h (Sat afternoon to Sun 14:00). Host it somewhere that never sleeps, not on a laptop, and log every decision for the write-up.
