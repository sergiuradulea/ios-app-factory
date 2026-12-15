export const meta = {
  name: 'factory-task',
  description: 'One try at one factory task: build, review, fix what the review proved',
  phases: [{ title: 'Build' }, { title: 'Review' }, { title: 'Fix' }],
}
// args: one task exactly as `factory.py next` or `running` printed it.
const t = args
const F = '/Users/sergiu/Documents/claude/ios-app-factory'
const FIX_ROUNDS = 2
const list = { type: 'array', items: { type: 'string' } }
const finding = {
  type: 'object', required: ['where', 'what', 'proof'],
  properties: { where: { type: 'string' }, what: { type: 'string' }, proof: { type: 'string' } },
}
const show = (ps) => ps.map((p, i) => `${i + 1}. ${p.where}: ${p.what}\n   shown by: ${p.proof}`).join('\n')

const about = `Task ${t.id}: ${t.title}
Done when: ${t.done_when}
Work only in this folder, a git worktree on branch task/${t.id}: ${t.dir}
Start every shell command with: cd ${t.dir}
Read CLAUDE.md and factory/spec.md there first, and the decisions so far in ${t.product}/factory/decisions.md.${t.ui ? ' This task has a screen: read factory/design.md if it exists; the approved screens are pictured in factory/prototype/, and the git tag prototype is that app.' : ''}
${t.answers.length ? `The owner answered earlier questions:\n- ${t.answers.join('\n- ')}` : ''}
The app runs in its own simulator, without a window: ${F}/sim.sh start ${t.dir} PORT, with shot and stop (API_PORT says where a server runs). It prints the simulator's id. Use it with the iOS Simulator control tool (load it with ToolSearch "iOS simulator"), always passing that id as device, or with xcrun simctl. Never open the Simulator app and never touch another simulator.
Use spare ports and a data folder outside the project for anything you start, and stop it when you finish. Start no other agents. Never use git stash: all worktrees share it.`

const finish = `Don't touch factory/, .claude/ or CLAUDE.md. Don't merge into main or push.
When done: commit, then \`git merge main\`, keeping what both sides meant if they clash, then run: ${t.check}
Fix what fails and commit everything.`

// A failed try is either a bug to track down or a list of proven findings to fix.
const earlier = t.failures.map((f, i) => `--- try ${i + 1}\n${f}`).join('\n')
const last = t.failures.at(-1) || ''
const history = !last ? '' : `
Earlier tries failed:
${earlier}
${last.startsWith('review found') ? 'The last one failed on proven findings. Fix exactly those.' : `Find the cause by ${F}/skills/diagnosing-bugs.md.`}
${t.failures.length >= 2 ? 'Two tries have failed, so doubt the idea behind them, not only the code. Before another fix, write down the one thing they took for granted and test it by running something. If it turns out wrong, start again from what that shows.' : ''}`

phase('Build')
const built = await agent(`${about}
${history}
This folder may hold work from an earlier run. Look at \`git log main..HEAD\`, \`git status\` and ${t.notes} (if it exists) first, and carry on from there. Keep that file short and current: what you tried, what's next.

Build exactly this task and nothing more, by the rules in CLAUDE.md and the ponytail skill if it is available.
Follow ${F}/skills/expo.md for anything in app/. Write tests by ${F}/skills/testing.md, and see each new one fail before you make it pass. Never delete, skip or loosen a test or a lint rule.
Try the result in the running app the way a user or caller would, not only through tests. APP.md says how to start and use the app. If your change makes APP.md wrong or incomplete, update it.${t.ui ? `
The screens already exist from the prototype: keep them, and replace what's made up behind them. Follow ${F}/skills/interactions.md for what it doesn't show.` : ''}
${finish}

Decide small unclear things yourself. In "assumptions", list only choices the owner might have made differently: what, why, and what it costs to change later.
Use "question" only for something that can't be undone, security, money, or when every way forward is a guess. The spec and decisions must not answer it already. Otherwise leave it empty.
In "new_tests", give each new test's command and how it failed before your code.`, {
  label: `build ${t.id}`, phase: 'Build', model: t.model,
  schema: {
    type: 'object', required: ['summary', 'check_passed', 'question', 'assumptions', 'new_tests'],
    properties: { summary: { type: 'string' }, check_passed: { type: 'boolean' }, question: { type: 'string' }, assumptions: list, new_tests: list },
  },
})
if (!built) return { id: t.id, result: 'interrupted' }
if (built.question) return { id: t.id, result: 'question', question: built.question }
if (!built.check_passed) return { id: t.id, result: 'fail', reason: `the check still fails: ${built.summary}` }

const bar = `A problem is something that must be fixed before this merges and that you can prove: something you ran and what it showed, a measurement, or the exact line that leaves part of "done when" or the spec unmet, hides an error, or makes a test unable to fail. Give the place and what goes wrong.
A hunch, a matter of taste, or something main already has is not a problem. No problems is a good answer.
In "unconfirmed", name every part of "done when" that you were meant to try but couldn't, such as when a tool needed the owner's permission, and what is needed to try it. Tests or reading the code don't replace trying it. Never get round a refusal. Otherwise leave it empty.
Don't run the check in this folder: it reinstalls everything under the other reviewers, and the merge runs it anyway.
"notes" is for at most three things the owner should know that don't block. Don't list what works.`
const review = (name, model, job) => () => agent(`${about}

Someone else built this. Review it; change no files in the project. See the change with: git diff main...HEAD
${job}
${bar}`, {
  label: `${name} ${t.id}`, phase: 'Review', model,
  schema: { type: 'object', required: ['problems', 'notes', 'unconfirmed'], properties: { problems: { type: 'array', items: finding }, notes: list, unconfirmed: list } },
})
// Small text tasks get one light reviewer.
const jobs = t.planned_model === 'haiku'
  ? [review('review', 'sonnet', 'It was planned as a small text change. Check that it does what the task says, changes nothing else, and weakens no test. If it changes something people see, look at it in the running app (APP.md says how).')]
  : [review('code', 'opus', `Give two verdicts in one review.
Does it do the job? Check every part of "done when", then look for bugs, missing cases, odd inputs, code that could be much simpler, and changed lines that don't trace back to the task. In a temporary copy outside the project, run the new tests against main's code: a new test that passes there proves nothing. Judge tests by ${F}/skills/testing.md. The builder's own account of them: ${built.new_tests.join('; ') || 'none'}
Is it safe? Look for access to other people's data, missing sign-in checks, injection, unsafe input, secrets in the code or in the app's bundle (anything named EXPO_PUBLIC_ is public), and private data in logs or outside SecureStore.
${t.ui ? '' : 'Then start the app as APP.md says and use the result for real, the way a caller would. If APP.md is wrong or leaves this out, that is a problem.'}
Are the builder's assumptions reasonable? ${built.assumptions.join('; ') || 'None stated.'}`)]
if (t.ui) jobs.push(review('ui', 'opus', `Use the real app in the simulator, started as APP.md says. Keep pictures and scripts outside the project. If APP.md is wrong or leaves this screen out, that is a problem.
Use the screen like a person would, from start to finish, including after something fails and then works again. Then follow ${F}/skills/ui-review.md against the prototype.`))

phase('Review')
const verdicts = await parallel(jobs)
if (verdicts.some(v => !v)) return { id: t.id, result: 'interrupted' }
const notes = verdicts.flatMap(v => v.notes)
const unconfirmed = verdicts.flatMap(v => v.unconfirmed)
let open = verdicts.flatMap(v => v.problems)

// Only the findings go round again, never a fresh full review: those always find something new.
for (let round = 1; open.length && round <= FIX_ROUNDS; round++) {
  phase('Fix')
  log(`${t.id}: ${open.length} findings, round ${round} of ${FIX_ROUNDS}`)
  const fixed = await agent(`${about}

A review of this task proved these problems. Two may describe the same cause.
${show(open)}

First note the commit you start from (git rev-parse HEAD). For each number, reproduce it, then fix the cause and nothing else, with a test that failed before the fix where a test can show it.
Take the smallest fix, and rather make the situation impossible than handle it: a button switched off while it saves beats code for two saves at once. Add no message, state or behaviour that the spec and the prototype don't have.
Dispute a finding instead of changing code when it is wrong (show why by running something), or when it needs such an addition and people would rarely meet it (say so; the owner will see it).
${finish}`, {
    label: `fix ${t.id}`, phase: 'Fix', model: t.model === 'haiku' ? 'sonnet' : t.model,
    schema: {
      type: 'object', required: ['start_commit', 'check_passed', 'summary', 'outcomes'],
      properties: {
        start_commit: { type: 'string' }, check_passed: { type: 'boolean' }, summary: { type: 'string' },
        outcomes: { type: 'array', items: { type: 'object', required: ['number', 'outcome', 'evidence'], properties: {
          number: { type: 'integer' }, outcome: { enum: ['fixed', 'disputed'] }, evidence: { type: 'string' } } } },
      },
    },
  })
  if (!fixed) return { id: t.id, result: 'interrupted' }
  if (!fixed.check_passed) return { id: t.id, result: 'fail', reason: `the check fails after fixing review findings: ${fixed.summary}`, notes }
  // Fixed findings come with a test that failed first and the check passed; only disputes get a second look.
  const disputed = fixed.outcomes.filter(o => o.outcome === 'disputed' && open[o.number - 1])
  if (!disputed.length) { open = []; break }
  const checked = await agent(`${about}

Check a fix; change no files in the project. The fixer disputed these findings:
${show(disputed.map(o => open[o.number - 1]))}

The fixer says:
${disputed.map((o, i) => `${i + 1}. ${o.evidence}`).join('\n')}

See the fix with: git diff ${fixed.start_commit}..HEAD
For each problem, repeat what proved it, in the running app where that's how it was shown. Look at nothing beyond these problems and what the fix itself broke.
In "still_open", list those you can still show, with fresh proof, plus two things the fix may have caused: something that worked before and that people would meet in normal use is now broken, or the fix added messages, states or behaviour nobody asked for.
Leave out a disputed finding if you can't show it, or if it is rare and loses nothing for good. Put it in "notes" in one line. Nothing else goes in "notes".`, {
    label: `recheck ${t.id}`, phase: 'Fix', model: 'opus',
    schema: { type: 'object', required: ['still_open', 'notes'], properties: { still_open: { type: 'array', items: finding }, notes: list } },
  })
  if (!checked) return { id: t.id, result: 'interrupted' }
  notes.push(...checked.notes)
  open = checked.still_open
}
if (open.length) return { id: t.id, result: 'fail', reason: `review found:\n${show(open)}\nThe builder had said: ${built.summary}`, notes }
// Work nobody could try is not a pass.
if (unconfirmed.length) return { id: t.id, result: 'question', question: `Built, but these could not be checked: ${unconfirmed.join('; ')}`, notes }
return { id: t.id, result: 'pass', summary: built.summary, assumptions: built.assumptions, notes }
