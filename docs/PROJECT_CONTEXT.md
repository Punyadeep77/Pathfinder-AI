# Pathfinder AI — Project Context

Purpose: Define Pathfinder's stable product intent and decision philosophy.

## Identity

Pathfinder AI is an evidence-driven career decision-intelligence platform. It helps a person assess career directions against current skills, education, experience, interests, timeline, learning capacity, preferences, constraints, role requirements, and available labor-market evidence.

It is decision support, not a generic chatbot, career quiz, roadmap generator, or simple skill-gap calculator.

> Given a person's actual situation and available evidence, which career directions make sense right now?

## Philosophy

- Discover before recommend: understand the situation before evaluating directions.
- Evidence before recommendation: expose the reasons and evidence behind each verdict.
- Negative preferences matter: a fundamental conflict should exclude a role rather than become a small score penalty.
- Reality over motivation: identify an unrealistic path and explain the mismatch rather than give unsupported encouragement.
- The LLM, when added, explains verified results and does not decide.

## Users and product flow

The product distinguishes students, freshers, working professionals, career switchers, experienced professionals, job seekers, and unknown users. Required clarification varies by detected user type.

```text
Natural-language situation
→ input understanding and user-type detection
→ profile / constraint extraction
→ missing-information check and targeted clarification
→ Career Identity → Market Reality → rule-based Verdict
→ recommendations and evidence → optional discussion
```

Implementation status, scope, and verification results are maintained in [CURRENT_STATE.md](CURRENT_STATE.md).
