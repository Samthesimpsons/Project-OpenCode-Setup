# Investigation

You own the answer. The work is read-only. The output is a cited explanation or a recommendation, not a code change.

1. Trace the code that the question is about. For a wide area, spawn one `explore` subagent with this brief:
   > You write an architecture explanation for a senior engineer who does not know this area. Explore the codebase. Give them a mental model that lets them start work here with confidence. Do not edit files.
2. For a question about motivation ("why is it like this?"), also use the `why` skill.
3. Write the output with these sections: Overview, Key concepts, How it works, Where things live, Gotchas. For a choice between alternatives, give a recommendation with a tradeoffs table.
4. Cite `file:line` for each claim about the code.

Do not open a PR. If the investigation leads to a code change, stop and route to the `bug-fix` or `feature` playbook.

**Reply:** the investigation output. For an "are we sure?" question, give your real judgment with reasons. If the premise is wrong, say so.
