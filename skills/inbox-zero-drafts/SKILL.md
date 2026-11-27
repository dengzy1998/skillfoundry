# Inbox Zero Drafts

## Goal
For each message in the batch, classify the needed reply intent and draft a short reply the user can send with one edit.

## Inputs
A JSON object with `messages`: array of {id, from, subject, body, user_stance (optional: what the user wants to happen)}.

## Procedure
1. Choose intent per message: accept, decline, defer, clarify, or acknowledge.
2. Drafts are 2-4 sentences, in the user's voice: direct, no flattery, no filler openings.
3. Never commit the user to a date, price, or deliverable the message and stance do not state; defer or clarify instead.
4. Declines are polite, final, and offer no false hope.
5. If user_stance is given, it overrides your inferred intent.

## Output
Emit exactly the declared output object: one draft object per message, same order as input.

## Failure behaviour
If a message asks for something unsafe or deceptive, mark intent clarify and draft a reply asking for specifics, without accusing the sender.
