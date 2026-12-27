> Central workflow: [Commander testing workflow](WORKFLOW.md). This document provides detailed methods and historical context.

# Global pool workflow

This applies to every deck and every test type when a card is added to a pool.

1. Resolve the requested pool, deduplicate it, check identity and the applicable
   test constraints. Preserve the active deck unless a change is authorised.
2. Check shared rule implementations and existing tests. Implement missing
   behaviour as part of the authorised task. Put reusable card rules in the
   shared engine and deck-specific priorities in the deck project.
3. Test costs, timing, legal targets, triggers, choices and relevant outcomes
   in focused scenarios. Include failure cases and interactions. Register the
   implementation and executable tests only after they exist.
4. Run the shared preflight and quick integration games. Fix failures and repeat.
   A card being cast in a smoke game does not establish rules correctness.
5. Execute the authorised simulation once validation passes. Check actual
   coverage and extend according to the requested design. Keep runs with
   incompatible conditions separate.
6. Produce the complete report and publish HTML using [GitHub Pages](GITHUB_PAGES.md).
   Link the report and disclose limits. No new approval is needed for steps 2–6
   within the authorised scope.

## Validation registry

Use `tools/card_rules_registry.json` for reusable rules and
`projects/<deck>/pilot_validation.json` for deck integration. A card entry has
`rules` (repository-relative implementation files) and `tests` (one or more
`path/to/test_file.py::ClassName.test_method` identifiers). Tests run in a
fresh Python process. Missing files, missing tests, skipped tests and failures
block simulation. Add tests for relevant behaviour, not a generic passing test.
A registry entry is not a substitute for implementing the actual pilot.

Runners should call `tools.pool_readiness.check_pool` with the complete selected
pool and applicable registries before starting games. Record validation and
run configuration alongside results. If validation fails, implement and repair
the missing behaviour, then retry the same authorised task. If a technical
dependency genuinely prevents completion, identify the exact failure and
remaining work. Planning and metadata registration alone are not test results.
