# 3. Motion: springs from Motion, page changes from view transitions

**Status:** accepted and implemented in two parts, December 2026: springs, page changes and lists first, then moments, sheets, large titles and the cursor.

## Context

Scolia's interface used short eased fades, and the design system said "Nothing bounces". We want it to feel like Apple's software: things move like physical objects, come from where you tapped and settle, without ever making anyone wait.

That takes these kinds of motion:

- Things moving on the live page: the current page's pill in the rail and dock, the selected tab, list items making room.
- Things arriving and leaving: menus, dialogs, new list items, deleted posts.
- Whole pages changing, a post's row growing into the post page, and the theme spreading across the screen.
- Moments that answer an action: a reaction, a bookmark, a vote, an accepted answer, a follow, a new notification.
- Gestures and scrolling: on phones, dialogs that are sheets you pull down to close, and large titles that tuck into the top bar as you scroll.

Pages must stay light for slow connections (design principle 6), reduced motion must be respected, and tests mustn't wait for animations.

## Decision

- **Three springs, set by duration and bounce** as Apple sets them: smooth (0.35s, no bounce), snappy (0.3s, bounce 0.2) and bouncy (0.45s, bounce 0.35, kept for moments). The same numbers drive the components (`spring` in `src/lib/motion.ts`) and CSS (the `--spring-*` tokens, as `linear()` curves).
- **Motion** (the `motion` package, formerly Framer Motion) animates things on the live page and things arriving and leaving: `layoutId` for the pills, `layout` and `AnimatePresence` for lists, menus and dialogs. Only its `m` components are used, inside `LazyMotion`, so its animation code (the `domMax` features: animations, layout and the drag the sheets need) is a separate file fetched after the first render. Until it arrives, anything that would start hidden starts in place.
- **React's `<ViewTransition>`** animates page changes, the post growing into its page, and the theme circle. It uses the browser's View Transitions API, so these are browser animations of snapshots rather than JavaScript running every frame. Browsers without the API change at once.
- **CSS** handles presses and small state changes, with the spring tokens.
- **Moments** are CSS keyframes on the bouncy spring (the pop, the burst's rays, the check drawing itself), so they need no JavaScript each frame. Numbers roll with `AnimatePresence`, one digit per place. `MorphButton`'s label swaps with `AnimatePresence`, and its width is a CSS transition measured in a layout effect: a Motion layout animation leaves an inline `transform: none`, which would stop the CSS press effect.
- **Sheets** use Motion's drag. The scrim follows the sheet through a subscription to its position rather than `useTransform`, which would bring Motion's interpolation into the first download.
- **Large titles** are CSS scroll-driven animations: a `view-timeline` on the title, shared with the top bar through `timeline-scope`. Scrolling runs no JavaScript, and browsers without them keep the plain title.
- **The cursor's ring** chases the pointer on the snappy spring in its own small loop (`src/lib/cursor.js`), in four integration steps a frame (one step damps it so much that it never overshoots), and stops once the ring is still.
- **Reduced motion:** `MotionConfig reducedMotion="user"` turns Motion's movement into fades. Under `prefers-reduced-motion`, CSS drops presses and the view-transition animations, and the theme switches at once. Sheets fade in place, bursts and the drawn check are off, buttons change size at once, large titles only fade, and the custom cursor is off.
- **Tests** run with animations off (`MotionGlobalConfig.skipAnimations`). One test file checks the motion rules themselves.

## Measured cost

Production build, gzip at its default level:

| | Before | Part 1 | Part 2 |
| --- | --- | --- | --- |
| JavaScript on the first load | 154.9 KB | 167.2 KB (+12.2 KB) | 170.0 KB (+2.8 KB) |
| Motion's animation code, fetched after the first page appears | none | 39.2 KB | 42.2 KB (+3.0 KB, mostly dragging) |

The plan estimated about 30 KB in all for part 1. The total is about 51 KB, but only 12 KB of it delays the first page. Part 2 adds 2.8 KB to the first load, and 1 KB of CSS (7.9 KB to 8.8 KB).

## Alternatives considered

- **CSS alone.** No dependency, but moving pills and reordering lists would mean measuring layouts by hand, and React removes elements before CSS could animate them out.
- **React Spring.** Real physics springs too, and it animates items in and out, but it has no layout animations: the sliding pills and lists making room would mean measuring layouts by hand.
- **View transitions for everything.** No JavaScript cost, but each one lays snapshots over the whole page while it runs. That suits a page change, not a list rearranging under your finger, so they're used only where the whole page, or the theme, changes.
- **Motion's full `motion` components.** Simpler to write, but all of Motion would load before the first page.

## Consequences

- Each kind of motion has one tool, and the rules are in the [design system](../DESIGN_SYSTEM.md#interaction-motion-and-the-cursor).
- The first load grows by 15 KB in all (12.2 KB in part 1, 2.8 KB in part 2); Motion's 42 KB arrives once the first page is up.
- `<ViewTransition>` is new in React. React holds a page change for up to half a second while a font the new page needs is still loading, so the Latin font files are now fetched once the first page has loaded.
- Opening a post from a list shows the row's copy at once and refreshes it in the background, so the row has something to grow into.
- Bouncy is kept for the pops: reactions, bookmarks, the accepted badge and the notification dot. Rolling numbers and Follow move on Snappy.
- `Modal` has to be inside `<AnimatePresence>` to leave, so each place that opens one wraps it.
- Part 2's browser checks found that the dialog backdrop had never shown: Tailwind's colour names are turned off in this project, so `bg-black/40` produced no CSS. The backdrop now uses a `scrim` token.
