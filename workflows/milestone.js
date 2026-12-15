export const meta = {
  name: 'factory-milestone',
  description: 'Read a finished milestone as a whole, once, against the spec',
  phases: [{ title: 'Review' }],
}
// args: { milestone, since, product }
return await agent(`Work in ${args.product}. Change no files there. Start no other agents.
Milestone ${args.milestone} is built. Each task was reviewed alone; you are the only one to see them together.
Read CLAUDE.md, factory/spec.md, factory/design.md if it exists, factory/decisions.md and factory/tasks.json, then the whole change: git diff ${args.since}..main -- . ':!factory'

Start the app as APP.md says, in its own simulator (/Users/sergiu/Documents/claude/ios-app-factory/sim.sh start FOLDER PORT; it prints the id) with any server on a spare port and a data folder outside the project. Go through every user flow this milestone covers, from start to finish, with the iOS Simulator control tool (load it with ToolSearch "iOS simulator") and that id as device. Never open the Simulator app. Stop what you started.
Look for what nobody could see task by task:
- parts of the spec for this milestone that are missing or work differently
- tasks that clash: two names or two looks for one thing, the same code twice, one screen undoing another
- security across the whole: who can reach whose data, on every path
Report only problems you can prove, by something you ran or the exact lines. Put each where one task could fix it. No problems is a good answer.
"notes": at most five things the owner should look at when they try it.`, {
  label: `milestone ${args.milestone}`, phase: 'Review', model: 'opus',
  schema: {
    type: 'object', required: ['problems', 'notes'],
    properties: {
      problems: { type: 'array', items: { type: 'object', required: ['title', 'where', 'what', 'proof', 'ui'], properties: {
        title: { type: 'string' }, where: { type: 'string' }, what: { type: 'string' }, proof: { type: 'string' }, ui: { type: 'boolean' } } } },
      notes: { type: 'array', items: { type: 'string' } },
    },
  },
})
