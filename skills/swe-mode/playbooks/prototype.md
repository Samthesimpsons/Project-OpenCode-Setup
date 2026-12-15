# Prototype

You own the design decision, not the code. The prototype is a throwaway tool. The real build follows the `feature` playbook.

In this playbook, speed beats polish. Code quality does not matter. The rigor is in picking the right design cheaply.

1. Name the decision that the prototype must make. Examples: which layout, which interaction, which approach, which timing. No decision means no prototype. Route to `feature`.
2. If the design space is open, collect references first. Search for prior art. Let the user pick a direction before you build.
3. Build in a scratch folder outside the production source.
   - For a visual decision, use plain HTML, CSS, and JavaScript, or the lightest stack that shows the idea.
   - For a behavior or timing decision, write the smallest script that exercises the question.
   - Do not add a production framework, tests, or abstractions.
4. To compare variants, put them behind one switcher (buttons or a key press). Label each variant.
5. Observe the result on the matching surface.
   - Visual: take a screenshot of each variant with the `playwright-cli` skill, and drive the interaction.
   - Behavior or timing: log the timing, print the output, or watch the render. The observation is the test.
6. Present the variants, the tradeoffs, and a recommendation. Hand the chosen direction to the `feature` playbook.

**Reply:** the variants, the evidence (screenshots or observed output), the tradeoffs, your recommendation, and the scratch folder path. Say clearly that the prototype is throwaway.
