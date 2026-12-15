# Diagnosing a failed try

For builders whose task failed before. Trimmed from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, © 2026 Matt Pocock) for agents that run alone.

**No theory before you can make it fail with one command.** Scale this to the problem: a missing dependency needs two minutes, not six steps.

1. **Make it fail.** Find one command you have actually run that shows the reported problem: a failing test, a `curl` against the running server, steps in the simulator with a picture at the end. It must fail for the reported reason, not a nearby one, give the same result every time, and take seconds. If the bug comes and goes, repeat the trigger until it fails often enough to work with.
2. **Shrink it.** Cut inputs, settings and steps one at a time, rerunning after each, until everything left is needed for the failure.
3. **List causes.** Compare with similar code that works, or with main. Follow the wrong value back to where it first goes wrong. Then write three to five causes, most likely first. Each must predict something: "if this is it, changing Y makes it go away". Drop any that predicts nothing.
4. **Test one at a time.** Change one thing per run. Prefer a debugger or one well-placed log over many. Tag temporary logs `[DEBUG-xxxx]`. For slowness, measure first.
5. **Fix the cause.** Turn the small failing case into a test where the bug really happens, see it fail, fix, see it pass, then rerun the command from step 1. If no test can reach it, say so instead of writing one that proves little.
6. **Clean up.** Remove tagged logs and scratch files. Say the cause in the commit message.

Never print a password, key or token; write `<REDACTED>`.

If nothing you try makes it fail, don't guess a fix. Return a failed check, with what you tried. Use `question` only for something the owner alone has.
