---
name: summarize-media
description: "Use to summarize, retell, or critique a video, article, blog post, or supplied media text. Read the complete source and produce a neutral summary with evidence-based critique. Not for extracting one fact or implementing the source's advice."
---

# Summarize Media

## When to Activate

Use for a requested summary, retelling, or evidence-based critique of a complete video, article, or supplied text. Do not use for implementing the source's advice or extracting a single fact.

Set `SKILL_ROOT` to the installed directory containing this file. Respond in the user's language, preserving quotations and identifiers in the original language. Honor any explicit request for a different format or for no critique.

## Workflow

1. Classify the input as a video, article, or supplied local text. If network use is not authorized, use only supplied or authorized local material.
2. Read the entire source before summarizing. For videos, run `$SKILL_ROOT/scripts/scout-video.sh <url>`, check feasibility, then run `$SKILL_ROOT/scripts/fetch-transcript.py <url> [lang] --outdir DIR`. Choose an explicit writable directory, read all chunks at `chunks_path`, and remove transcript artifacts afterward. Never use browser cookies or profiles to bypass restrictions.
3. For articles, use a full-page reader or an authorized public snapshot. For offline inputs, read all supplied text or caption cues. If the full source is unavailable, state the gap and ask for a complete copy; do not present excerpts as the whole source.
4. Produce a concise structured summary, preserving source order. Attribute opinions, estimates, and proposals to the author; do not present them as established facts.
5. Separate critique from the neutral summary. For each material issue, identify the claim, quote the relevant source briefly, and explain the counter-evidence or logical defect. Name independent authorities when available; do not invent evidence or claim independent verification that did not occur. Report relevant limits when evidence is insufficient.
6. Review the draft for coverage, attribution, neutral tone, accurate quotations, and unsupported criticism before delivery. Do not send source material to external reviewers without authorization.

## Default format

- Title and source link, or a neutral source label if no title or link exists.
- Short contents list when useful.
- Sections following the source's structure and order, with short paragraphs covering substantive claims, numbers, mechanisms, and decisions.
- A separate critique section covering only substantiated concerns. If none are established, say so only when supported; otherwise describe the verification limit.

Use standard Markdown and keep the response concise. Omit filler, repetition, and promotional framing. Use named subheadings only when the source has meaningful subtopics.

## Prerequisites and scripts

The online video workflow needs Bash, jq, yt-dlp, Python 3, and an available SRT caption track. The article workflow needs a full-page reader. Local text needs no network. The scripts do not transcribe audio.

- `scripts/scout-video.sh`: inspect video metadata and caption feasibility without downloading media.
- `scripts/fetch-transcript.py`: anonymously retrieve captions into the required explicit `--outdir`, producing text and chunk paths as JSON.
- `tests/test_fetch_transcript.py`: offline transcript lifecycle tests using synthetic captions.
