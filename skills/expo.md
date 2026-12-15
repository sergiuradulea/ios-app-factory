# Building with Expo

For SDK 58. Facts agents often get wrong, checked 14 Dec 2026 against Expo's docs and package versions. If the code and this file disagree, trust the installed version's own types.

- Add packages with `npx expo install`, never `npm install`: npm's newest is often too new for the SDK. SDK 58 goes with React Native 0.88, Reanimated 4.7, Worklets 0.13, Gesture Handler 3.3.
- Prefer, in this order: what iOS already has (`expo-router` native tabs, native stack headers, `formSheet`, share sheet, system pickers), an Expo package, then your own. A new package with native code needs a reason in "assumptions".
- Native tabs: import from `expo-router/native-tabs`. No home-made tab bar.
- Never import from `@react-navigation/*`; use `expo-router/react-navigation`.
- Gestures are hooks: `usePanGesture({ onActivate, onUpdate, onDeactivate })`, not `Gesture.Pan()`. From an animation to normal code: `scheduleOnRN`, not `runOnJS`.
- `InteractionManager` is gone. `File.write()` is async.
- Scroll views: `contentInsetAdjustmentBehavior="automatic"`. Shadows: `boxShadow`. Rounded corners: `borderCurve: 'continuous'`.
- Long lists: FlashList, without `estimatedItemSize`. `@expo/ui` needs a `Host` around it, and its `List` isn't made for long lists.
- Size from `useWindowDimensions()`, never from `Dimensions.get` when a file loads.
- Colours, sizes, type and motion come only from the product's tokens file.
- Data in `expo-sqlite`, with numbered migrations that are never edited once merged. Tokens and passwords in SecureStore with `WHEN_UNLOCKED_THIS_DEVICE_ONLY`.
- Ask for a permission when the person does the thing that needs it, never at first launch, and say why in plain words.
- Tests with React Native Testing Library 14 are async: `await render(...)`. Find things by role and label.
