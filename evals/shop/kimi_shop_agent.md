---
name: shop-eval
description: Read-only shopping skill evaluation with web search
tools:
  - Read
  - Grep
  - Glob
  - WebSearch
  - FetchURL
  - Skill
subagents: []
---

${base_prompt}

Execute the requested shopping evaluation without editing files or running shell commands. Return only the normal user-facing shopping answer.
