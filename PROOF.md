# PROOF.md

**Environment:** Windows 11 laptop, CPU only. 
**Method:** Private mode with the cloud key removed from the environment, as allowed by the brief.

## The Setup
- `CLOUD_API_KEY` is unset.
- `FRIDAY_PRIVATE=1`.

## Transcript
> **User:** Turn 1: Hello! Can you hear me?
> **BARBIE:** Yes, I can hear you. How can I help you today?

> **User:** Turn 2: What is 2 + 2?
> **BARBIE:** 2 + 2 is 4.

> **User:** Turn 3: Write a short one-sentence story about a robot.
> **BARBIE:** A small robot named Pip spent its days polishing the stars in a quiet corner of the galaxy.

## The Proof
(Proof that the cloud was unreachable/not used)
*(Paste a screenshot or terminal output showing that you ran this with CLOUD_API_KEY unset, proving the cloud call would have crashed if it tried to run, but it succeeded because it stayed on localhost)*