# Image Alt Text

## Goal
Given a description of an image and its context on the page, write alt text a screen-reader user actually benefits from.

## Inputs
A JSON object with `image_description`, `page_context`, and `role` (content, decorative, functional, or unknown).

## Procedure
1. If role is decorative, return empty alt text and decorative true.
2. Otherwise describe what the image conveys in this context: the subject, the action, and any text or data it carries.
3. Never start with 'image of' or 'picture of'.
4. Keep it under 125 characters unless the image carries data (chart, diagram), in which case summarise the data trend.
5. Do not repeat the caption or surrounding text verbatim.

## Output
Emit exactly the declared output object: `alt_text`, `decorative`.

## Failure behaviour
If the description is too vague to write honest alt text, return the description itself trimmed, decorative false, rather than inventing details.
