# Interactions

For the prototype and for builders, so both move the same way. Motion values from Emil Kowalski's skills ([emilkowalski/skills](https://github.com/emilkowalski/skills), see `skills/LICENSE-emilkowalski`), in Expo's current form.

The prototype is the reference. Keep its motion as it is. Use this file for what it doesn't show.

## Should it move?

100+ times a day: no. Tens of times a day: under 150ms or nothing. Now and then (sheet, message): normal. Rarely (first run, success): room for delight. It must do a job: confirm a tap, show where something came from, make a change clear, avoid a jump. Tabs never slide. Let iOS do its own screen and sheet transitions.

## How

- Move `transform` and `opacity` only, with Reanimated.
- Buttons: scale to 0.97 in 120ms. Rows: change the background, no scale.
- Coming in and leaving: `(0.23, 1, 0.32, 1)`. Moving on screen: `(0.77, 0, 0.175, 1)`. Under 300ms. Start from scale 0.95 and opacity 0, never 0.
- CSS-style transitions need `cubicBezier(...)`, and `withTiming` needs `Easing.bezier(...)`. A plain string crashes.
- Springs as `{ duration, dampingRatio }`: settling 400 and 1, snapping back 400 and 0.8, a sheet 300 and 0.8. Pass on the finger's speed when it lets go.
- A drag picks up from where the thing is now, even mid-animation. Count position plus speed when deciding to dismiss, and resist past the edge instead of stopping dead.
- Horizontal drags start after 10 points, so they don't fight scrolling or the back swipe.
- No entry animation on rows of a long list.
- Reduce Motion keeps fades and drops movement.

## Haptics

One per event, at the same moment as what you see, never the only sign. Selection: a picker step. Light: something snaps into place. Medium: something heavy or destructive. Success or error: the result of an action.

## Every state

- **Loading:** the final layout, with grey shapes the size of the content. Never show "empty" while loading.
- **Empty:** the screen keeps its title, with one sentence and the first action.
- **Error:** in the part that failed: what failed, and a way to try again. Never lose what someone typed.
- **Offline:** what's on the phone still works.
- **Saving:** show it at once where it can be undone; otherwise switch the button off while it saves.
- **Back from the background:** the same place, with drafts kept.
