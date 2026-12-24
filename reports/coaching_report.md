# Agent coaching report

Client: Quillfern Mutual help desk (fictional). Data: synthetic transcripts.

| Agent | Calls | Avg QA score | Critical-fail rate | Talk ratio | Interruptions/call |
|---|---|---|---|---|---|
| A01 Ilse Marwood | 33 | 92.2 | 3% | 0.70 | 0 |
| A02 Tomas Brecken | 41 | 78.5 | 39% | 0.68 | 0.29 |
| A03 Priya Halvorsen | 44 | 80.2 | 46% | 0.70 | 0.09 |
| A04 Jonah Delacroix-Witt | 37 | 72.2 | 22% | 0.67 | 0.35 |
| A05 Keiko Arundel | 35 | 86.8 | 11% | 0.70 | 0.09 |
| A06 Samir Otterby | 28 | 73.3 | 71% | 0.68 | 0.14 |
| A07 Lena Vashti | 40 | 81.5 | 35% | 0.70 | 0.12 |
| A08 Owen Treadgold | 42 | 77.4 | 31% | 0.68 | 0.19 |

## A01 — Ilse Marwood

- **empathy**: 73% pass (team 69%). Acknowledge the customer's feeling in one sentence before moving to the fix.
  - Example: CALL-00022 — No empathy statement detected.
- **resolution_confirmation**: 88% pass (team 75%). Ask 'Does that fully resolve your question?' before closing.
  - Example: CALL-00007 — Agent did not confirm the issue was resolved.
- **Compliance – verified_before_account_details**: 1 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00055 @ 00:17 — "Your claim CLM-65592149 is showing as under review with an adjuster."

## A02 — Tomas Brecken

- **hold_etiquette**: 6% pass (team 44%). Ask permission before a hold and thank the customer when you return.
  - Example: CALL-00001 @ 02:15 — "Right, I'm back."
- **disclosure**: 68% pass (team 83%). Read the recording disclosure word for word in the opening.
  - Example: CALL-00001 — Recording disclosure not read.
- **Compliance – disclosure_timely**: 13 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00001 — Disclosure never read.
- **Compliance – verified_before_account_details**: 3 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00046 @ 00:19 — "I can see your policy renews the the 25th of June and the premium is $180.08 a month."
- **Compliance – no_prohibited_promise**: 1 call(s). Do not guarantee claim outcomes; say the adjuster decides.
  - Example: CALL-00008 @ 01:03 — "You'll definitely be covered for that, one hundred percent."
- **Listening**: 0.29 interruptions per call. Let the customer finish.

## A03 — Priya Halvorsen

- **identity_verification**: 70% pass (team 91%). Run the two-factor ID check (name + DOB/postcode/policy no.) before touching the account.
  - Example: CALL-00002 — No identity verification step found.
- **empathy**: 68% pass (team 69%). Acknowledge the customer's feeling in one sentence before moving to the fix.
  - Example: CALL-00002 — No empathy statement detected.
- **Compliance – disclosure_timely**: 5 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00015 — Disclosure never read.
- **Compliance – verified_before_account_details**: 19 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00002 @ 00:18 — "I see the last payment of $72.84 was taken on the 25th of March."
- **Compliance – no_prohibited_promise**: 2 call(s). Do not guarantee claim outcomes; say the adjuster decides.
  - Example: CALL-00073 @ 02:12 — "You'll definitely be covered for that, one hundred percent."

## A04 — Jonah Delacroix-Witt

- **closing**: 62% pass (team 82%). Close with a thank-you and the company name; avoid abrupt 'bye'.
  - Example: CALL-00003 @ 01:51 — "Alright, that's it then."
- **greeting**: 73% pass (team 91%). Open every call with a salutation, the company name and your first name.
  - Example: CALL-00011 @ 00:00 — "Yeah, go ahead. Please be aware calls are recorded and monitored for training purposes."
- **Compliance – disclosure_timely**: 6 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00010 — Disclosure never read.
- **Compliance – verified_before_account_details**: 3 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00125 @ 00:19 — "I can see your policy renews on the 14th of June and the premium is $150.19 a month."
- **Compliance – no_prohibited_promise**: 8 call(s). Do not guarantee claim outcomes; say the adjuster decides.
  - Example: CALL-00004 @ 01:09 — "Don't worry, I guarantee the claim will be approved."
- **Listening**: 0.35 interruptions per call. Let the customer finish.

## A05 — Keiko Arundel

- **resolution_confirmation**: 54% pass (team 75%). Ask 'Does that fully resolve your question?' before closing.
  - Example: CALL-00027 — Agent did not confirm the issue was resolved.
- **empathy**: 86% pass (team 69%). Acknowledge the customer's feeling in one sentence before moving to the fix.
  - Example: CALL-00027 — No empathy statement detected.
- **Compliance – disclosure_timely**: 3 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00043 — Disclosure never read.
- **Compliance – verified_before_account_details**: 1 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00269 @ 00:19 — "I see the last payment of $172.40 was taken on the 23rd of June."

## A06 — Samir Otterby

- **disclosure**: 57% pass (team 83%). Read the recording disclosure word for word in the opening.
  - Example: CALL-00050 — Recording disclosure not read.
- **resolution_confirmation**: 64% pass (team 75%). Ask 'Does that fully resolve your question?' before closing.
  - Example: CALL-00040 — Agent did not confirm the issue was resolved.
- **Compliance – disclosure_timely**: 12 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00050 — Disclosure never read.
- **Compliance – verified_before_account_details**: 11 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00052 @ 00:16 — "Your claim CLM-29204927 is showing as under review with an adjuster."
- **Compliance – no_prohibited_promise**: 2 call(s). Do not guarantee claim outcomes; say the adjuster decides.
  - Example: CALL-00108 @ 01:11 — "Don't worry, I guarantee the claim will be approved."

## A07 — Lena Vashti

- **closing**: 60% pass (team 82%). Close with a thank-you and the company name; avoid abrupt 'bye'.
  - Example: CALL-00005 @ 02:54 — "Cool. Bye."
- **identity_verification**: 82% pass (team 91%). Run the two-factor ID check (name + DOB/postcode/policy no.) before touching the account.
  - Example: CALL-00092 — No identity verification step found.
- **Compliance – disclosure_timely**: 4 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00059 — Disclosure never read.
- **Compliance – verified_before_account_details**: 12 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00091 @ 00:13 — "Your claim CLM-47674933 is showing as under review with an adjuster."

## A08 — Owen Treadgold

- **hold_etiquette**: 12% pass (team 44%). Ask permission before a hold and thank the customer when you return.
  - Example: CALL-00033 @ 00:52 — "One sec, I'm putting you on hold."
- **empathy**: 62% pass (team 69%). Acknowledge the customer's feeling in one sentence before moving to the fix.
  - Example: CALL-00023 — No empathy statement detected.
- **Compliance – disclosure_timely**: 6 call(s). Disclosure must be read within the first 60 seconds.
  - Example: CALL-00124 — Disclosure never read.
- **Compliance – verified_before_account_details**: 8 call(s). Never read policy, claim or payment details before ID is verified.
  - Example: CALL-00058 @ 00:13 — "Your claim CLM-36930522 is showing as under review with an adjuster."
- **Compliance – no_prohibited_promise**: 1 call(s). Do not guarantee claim outcomes; say the adjuster decides.
  - Example: CALL-00023 @ 00:51 — "You'll definitely be covered for that, one hundred percent."
