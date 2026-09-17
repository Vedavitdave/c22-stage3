# Submission email — DRAFT ONLY

**Not sent. No recipient address is filled in — add C22's own address before sending.**

---

**To:** _[C22 programme contact — fill in]_
**Subject:** Stage 4 submission — Vedavit Dave (Solo 7) — C22 Sentinel

---

Hi _[name]_,

Please find my Stage 4 submission attached — the two graded deliverables:

1. **C22_Stage4_Final_Report_Vedavit_Dave.pdf** — the written report: the research journey
   across Stages 1–4, the models explored, the one-look validation results, the limitations,
   and what I think C22 should do next.

2. **C22_Sentinel_Prototype_Vedavit_Dave.zip** — the runnable prototype. `START_HERE.md` at
   the archive root gets you to a working demonstration in about three minutes on synthetic
   data; no real trading records are included.

**The short version.** Sentinel is a behavioural risk early-warning layer. It ranks accounts
by breach risk during a campaign, explains each score, and afterwards reports honestly whether
its warnings actually warned. It sits alongside C22's automatic max-drawdown enforcement and
changes nothing about any account.

It was validated once, under a locked protocol, on the sealed campaigns 67–82: PR-AUC 0.6039
against a corrected hand-built baseline of 0.5250, a difference of +0.079 with a
person-clustered confidence interval excluding zero, and a monotone breach-proxy separation
from 26.5% in Green to 69.3% in Critical. The returning versus first-appearance ordering
replicated the development expectation that was recorded before the seal was opened.

**Two things I want to flag rather than bury.** The locked fade gate failed its confirmatory
test (−$5.84 per lot, interval spanning zero), and a follow-up directional sprint rejected
both of its pre-registered candidates — so no fade strategy is proposed for use. And roughly
30–38% of Red/Critical alerts in validation arrived too late to act on, which is a real
constraint on what any intervention could look like.

**What I'm asking for.** A two-week shadow pilot: Sentinel scores live campaigns, changes
nothing, and afterwards we compare its warnings against C22's official breach records — the
one input the research has never had, since validation used a realised-equity proxy. The pilot
plan, its success criteria and its KPIs are in the report and in the package.

Happy to walk through the dashboard live at whatever point is useful.

Thanks for a genuinely interesting problem — the Stage 3 feedback on re-scoping the habit
reconstruction into a risk score is what this whole submission grew out of.

Best regards,
Vedavit Amit Dave
Solo entry 7
_[contact details]_
