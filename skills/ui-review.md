# Checking a screen on iPhone

For the UI reviewer, for builders before they finish, and for the prototype before the owner sees it.

## Against the prototype

1. Same simulator, same data, next to the pictures in `factory/prototype/`. For motion or anything unclear, run the app at the git tag `prototype` beside it.
2. What counts: a difference over 2 points, a different colour, font or other design value, missing content, or broken behaviour. "Feels a bit tight" doesn't. Ignore what comes only from different data.
3. Check in the code that sizes and colours come from the tokens file.
4. Try the screen with nothing, one item and ten times the usual, and with one very long word.
5. Do it once more on the smallest phone: `DEVICE="iPhone 17e"`.
6. If the change touched a shared component or the tokens, look at up to five other screens that use it.
7. The prototype's wording is final.

Never change the prototype. If it is wrong itself, put that in the notes.

## Clear faults

These are problems even if the prototype has them. Say the phone, the setting, the steps and what you saw.

- Anything under the island, the home bar or the keyboard, or a field the keyboard hides while typing in it
- Text cut off or overlapping at the largest size: `xcrun simctl ui ID content_size accessibility-extra-extra-extra-large`, then back to `large`
- Text or controls hard to see in dark mode, if the spec has it: `xcrun simctl ui ID appearance dark`. Contrast 4.5:1 for text, 3:1 for controls
- A control with no name, role or state for VoiceOver, or read in the wrong order
- Something to tap that is smaller than 44 by 44 points
- Something only a swipe or a long press can do
- A blocked back swipe
- A second tap that does the thing twice
- "Empty" shown while it's loading
- An error that doesn't say what to do next, or that stays after the retry worked
- Deleting something with no undo and no confirmation
- Meaning shown by colour, movement or haptics alone
- Movement that ignores Reduce Motion
- Purple gradients, mascots, emoji as icons, or filler text

Report the cause once, not every place it shows.

## Looks generated

For new designs only, before the owner sees them. One of these is a choice; several together look machine-made:

- cards inside cards, borders around every box, a divider between everything
- "Good morning, NAME" headings, small labels above headings, all-caps subtitles, full stops in titles
- tags, pills and count badges everywhere, icons in tinted circles
- gradients, many shades and opacities of one colour, a serif or italics only for effect
- more detail and more words than the screen needs
