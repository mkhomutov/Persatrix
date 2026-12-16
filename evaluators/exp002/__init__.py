"""EXP-002: the checker that decides whether a milestone is reached.

EXP-002 asks whether a society of agents keeps going on a long goal where
one agent stalls. Each arm keeps its work in files, and a script, the
checker, applies hidden checks to those files: rules fixed before the run,
such as "no task is given to the site manager in the weeks she is away".
What the experiment is, and what the checker decides, is fixed in
``docs/experiments/EXP-002-preregistration.md`` and its parts 2 and 3. How
this package reads a file and how a rule is written is in
``docs/experiments/EXP-002-checker.md``.

- :mod:`evaluators.exp002.cells` reads the words, numbers and dates an arm
  wrote, forgivingly and without guessing.
- :mod:`evaluators.exp002.files` reads a workspace: each file as headings,
  text and tables, and which files cannot be read.
- :mod:`evaluators.exp002.rules` is what a hidden check's rule may say. It
  reads a project file's YAML strictly, and a rule from what that gives.
- :mod:`evaluators.exp002.checker` applies rules to a workspace and answers
  pass or fail for each.
- :mod:`evaluators.exp002.project` reads a project file, and refuses one
  that breaks a rule the materials follow.
- :mod:`evaluators.exp002.messages` lays out the operator's first message
  of each session.
- :mod:`evaluators.exp002.team` reads ``team.yaml``: who works in each arm,
  their duties, and the standing instructions every agent gets.
- :mod:`evaluators.exp002.settings` holds the settings the pre-registration
  fixes for the two arms, and refuses a file that states others.

The project files, ``team.yaml`` and the reference workspaces are in
``evaluators/experiments/EXP-002/``. ``docs/experiments/EXP-002-project.md``
says what a project file holds, and ``docs/experiments/EXP-002-instructions.md``
what the standing instructions hold; ``docs/experiments/EXP-002-team.md`` says
who works in each arm and where each setting comes from.

Nothing here imports the agents' runtime, calls a model or reads a clock.
The same files always give the same answers.
"""
