# 3. Motion: springs from Motion, page changes from view transitions

**Status:** accepted and implemented, December 2026.

## Context

Scolia's interface used short eased fades, and the design system said "Nothing bounces". We want it to feel like Apple's software: things move like physical objects, come from where you tapped and settle, without ever making anyone wait.

That takes three kinds of motion:

- Things moving on the live page: the current page's pill in the rail and dock, the selected tab, list items making room.
- Things arriving and leaving: menus, dialogs, new list items, deleted posts.
- Whole pages changing, a post's row growing into the post page, and the theme spreading across the screen.

Pages must stay light for slow connections (design principle 6), reduced motion must be respected, and tests mustn't wait for animations.

## Decision

- **Three springs, set by duration and bounce** as Apple sets them: smooth (0.35s, no bounce), snappy (0.3s, bounce 0.2) and bouncy (0.45s, bounce 0.35, kept for moments). The same numbers drive the components (`spring` in `src/lib/motion.ts`) and CSS (the `--spring-*` tokens, as `linear()` curves).
- **Motion** (the `motion` package, formerly Framer Motion) animates things on the live page and things arriving and leaving: `layoutId` for the pills, `layout` and `AnimatePresence` for lists, menus and dialogs. Only its `m` components are used, inside `LazyMotion`, so its animation code (the `domLayout` features) is a separate file fetched after the first render. Until it arrives, anything that would start hidden starts in place.
- **React's `<ViewTransition>`** animates page changes, the post growing into its page, and the theme circle. It uses the browser's View Transitions API, so these are browser animations of snapshots rather than JavaScript running every frame. Browsers without the API change at once.
- **CSS** handles presses and small state changes, with the spring tokens.
- **Reduced motion:** `MotionConfig reducedMotion="user"` turns Motion's movement into fades. Under `prefers-reduced-motion`, CSS drops presses and the view-transition animations, and the theme switches at once.
- **Tests** run with animations off (`MotionGlobalConfig.skipAnimations`). One test file checks the motion rules themselves.

## Measured cost

Production build, gzip at its default level:

| | Before | After |
| --- | --- | --- |
| JavaScript on the first load | 154.9 KB | 167.2 KB (+12.2 KB) |
| Motion's animation code, fetched after the first page appears | none | 39.2 KB |

The plan estimated about 30 KB in all. The total is about 51 KB, but only 12 KB of it delays the first page.

## Alternatives considered

- **CSS alone.** No dependency, but moving pills and reordering lists would mean measuring layouts by hand, and React removes elements before CSS could animate them out.
- **React Spring.** Real physics springs too, and it animates items in and out, but it has no layout animations: the sliding pills and lists making room would mean measuring layouts by hand.
- **View transitions for everything.** No JavaScript cost, but each one lays snapshots over the whole page while it runs. That suits a page change, not a list rearranging under your finger, so they're used only where the whole page, or the theme, changes.
- **Motion's full `motion` components.** Simpler to write, but all of Motion would load before the first page.

## Consequences

- Each kind of motion has one tool, and the rules are in the [design system](../DESIGN_SYSTEM.md#interaction-motion-and-the-cursor).
- The first load grows by 12 KB; Motion's 39 KB arrives once the first page is up.
- `<ViewTransition>` is new in React. React holds a page change for up to half a second while a font the new page needs is still loading, so the Latin font files are now fetched once the first page has loaded.
- Opening a post from a list shows the row's copy at once and refreshes it in the background, so the row has something to grow into.
- Bouncy is reserved for the moments planned next: reactions, votes, accepted answers and follows.
