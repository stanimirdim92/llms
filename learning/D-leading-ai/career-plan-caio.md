# From AI engineer to Chief AI Officer

A personal plan, written November 2026. The learning material is in this folder (Track D on the
[AI Map](https://claude.ai/artifact/5KRkq84PEj5zvbtbBnqmzj)); this file is about the path and
the evidence each step needs. Edit it freely: the sync script never touches it.

## What the role actually is

A Chief AI Officer answers for AI across the whole company: which problems AI should solve and
what that is worth, the budget and the team, the platform and vendors, risk and regulation, and
the measured result. Three things decide who gets the job, roughly in this order:

1. **A record of AI that paid off.** Shipped systems with numbers attached: revenue, cost, time
   saved, quality. This counts for more than any certificate.
2. **Trust from the business side.** Being the person a CEO or CFO asks "should we do this, and
   what will it cost?" and gets a straight, correct answer from.
3. **Leading people and risk.** Hiring and growing a team, and keeping the company out of
   trouble (security, data, the EU AI Act, which applies to you because you work in the EU).

Two honest notes. The title varies: in a small or mid-sized company the same job is usually
"Head of AI" or "VP of AI", and that is the realistic target first. And the path is not only
technical: many CAIOs come from data or analytics leadership, so the business half of this plan
matters as much as the engineering half.

## The ladder

Timeframes are typical, not promises. Moving up is decided by the evidence column, not by time.

| Level | You own | Evidence that you're ready for the next level |
|---|---|---|
| **0. Engineer moving into AI** (now, 0–6 months) | Your own projects | `portfolio` deployed, with an eval suite in CI and a cost-per-request report |
| **1. AI engineer** (6–18 months) | One AI feature in production at work | A shipped feature with a before/after metric, evals that gate changes, a known cost per request |
| **2. Lead / staff AI engineer** (1.5–3 years) | AI standards for a team or product area | A team-wide eval and model-upgrade practice, a written AI-use policy that people follow, engineers you mentored |
| **3. Head of AI / AI engineering manager** (3–5 years) | The AI roadmap, budget, hiring and vendors across products | A portfolio of use cases with measured ROI, a team you built, an AI system inventory ready for an audit |
| **4. VP AI / Chief AI Officer** (5+ years) | Company AI strategy, reporting to the CEO and board | Company-level results, regulatory readiness, and an operating model that works without you in every decision |

## What to learn at each level

- **Levels 0–1:** the Builder track, Stages 2, 7, 8 and 9, plus Track A. Evals are the skill that
  separates you here: they are how you prove a feature works, and later how you prove an
  investment paid off.
- **Level 2:** Track C, and the short reads in Track D: Mollick's *Making AI Work*, Ng's *AI
  Transformation Playbook*, the EU AI Act summary and the NIST AI RMF. About 6 hours.
- **Level 3:** the rest of Track D's core with certificates through Coursera Plus: Wharton's *AI
  Strategy and Governance* and Duke's *Managing Machine Learning Projects*. Then *Navigating
  Generative AI for Leaders* and the Microsoft CoE guide for organisation design. Learn the money
  side: unit economics of LLM features (the CRV and a16z pieces), budgets, and how your company's
  P&L works.
- **Level 4:** mostly learned by doing. Read the CAIO material in Track D (OMB M-25-21, the IBM
  pieces) to see how others define the role, and keep the McKinsey and IBM reports for numbers.

Throughout: keep technical credibility. Review designs, read evals, ship something small every
quarter. A CAIO who cannot judge a technical claim gets sold to.

## The next 90 days

1. **Finish what is in motion.** Deploy `portfolio` to the droplet and get the weekly eval
   running. Then do the evals reading in order: the ByteByteGo excerpt, Neural Maze Lesson 5, and
   a walk through `portfolio/scripts/run_eval.py`.
2. **Find one AI opportunity at work.** Write a one-page proposal: the problem, who it helps, the
   expected value, the cost per request and per month, and how you will measure success. Get it
   approved and ship the smallest version.
3. **Draft an AI-use policy v0 for your team**, using the EU AI Act summary and the NIST AI RMF
   *Govern* function: which tools are allowed, what data may go to which model, who reviews
   AI-written code. Small, practical, adopted beats complete and ignored.
4. **Start a decision log.** Every AI decision you make or influence: options, choice, cost,
   result. This becomes your evidence for the next level and the material for interviews.
5. **Write in public once a month**, a short post on something you shipped or measured. A CAIO
   needs an external voice, and it takes years to build.

## How to check progress

Every quarter, answer three questions in the decision log:

- What AI outcome did I own this quarter, and what number moved?
- Who asked me for an AI decision who wouldn't have a year ago?
- Which item in the evidence column of my level can I now show?
