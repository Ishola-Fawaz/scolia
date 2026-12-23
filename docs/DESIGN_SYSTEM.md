# Scolia design system

The single reference for how Scolia looks, reads and behaves: brand principles, design tokens, components, the cursor and the logo. Frontend, UI/UX and anyone writing copy should work from this file.

> **The look in one line:** black and white, one column, pills everywhere, and the scholarship supplies the colour.

## Contents

1. [Principles](#principles)
2. [Voice and copy](#voice-and-copy)
3. [Logo](#logo)
4. [Colour](#colour)
5. [Typography](#typography)
6. [Spacing, radius and sizes](#spacing-radius-and-sizes)
7. [Layout](#layout)
8. [Shapes, elevation and icons](#shapes-elevation-and-icons)
9. [Interaction, motion and the cursor](#interaction-motion-and-the-cursor)
10. [Accessibility](#accessibility)
11. [Components](#components)
12. [Implementation](#implementation)
13. [Appendix: logo SVG files](#appendix-logo-svg-files)

## Principles

1. **Content first, chrome last.** The interface is monochrome so that what people write, ask and share stands out. If a screen needs colour to be understood, the hierarchy is wrong.
2. **One column, one conversation.** The feed, a thread and a question all read as a single column in the X and Threads tradition: avatar on the left, words on the right, hairlines between posts. People should always know where a conversation starts and where they are in it.
3. **Quiet by default, clear when it matters.** Colour appears only as a signal. Green means an answer was accepted or a file passed its scan. Red means an error or something removed. Nothing else is coloured.
4. **Calm, not compulsive.** No streak pressure, no red badge counts, no infinite urgency. Notifications show a dot, not a number. A chronological feed is always one tap away.
5. **Pseudonymous by design.** Handles carry identity. Real names, institutions and departments are optional and never required to look complete.
6. **Global and accessible.** Text meets WCAG AA in both themes, everything works by keyboard, layouts survive long names and right-to-left scripts, and pages stay light enough for slow connections.

## Voice and copy

Scolia sounds like a good tutor: plain, precise and encouraging. It explains; it never hypes.

- Sentence case everywhere: "Post answer", not "Post Answer".
- Verbs on buttons: "Ask a question", "Upload resource", "Join community".
- Short and specific: "Answer accepted" beats "Congratulations! Your answer has been accepted!"
- Talk to people as "you". Avoid "Oops", jokes in errors and exclamation marks.
- Say what happens next: "Your file is being checked. It will appear in the library in a few minutes."
- Empty states teach: "No questions yet. Ask the first one, and people who follow Physics will see it."

| Do | Don't |
| --- | --- |
| "Can't post yet. Check your internet connection and try again." | "Oops! Something went wrong 😢" |
| "Removed for breaking community rules. You can appeal." | "This content is not allowed." |
| "3 new answers" | "🔥 Your question is blowing up!" |

## Logo

The mark is Scolia's pill S drawn as one continuous thread, closed by an open book. The same book dots the i in the wordmark: the thread is the conversation, the book is what people learn from each other. The wordmark is "scolia" in lowercase Bricolage Grotesque Bold, tracked −3% and converted to outlines, so it never depends on the font being installed.

- **Files:** the SVG source for every version is in the [appendix](#appendix-logo-svg-files). Save each block as the file name shown and keep them in the frontend's `public/brand/` folder. Export PNGs (app icons, Open Graph images) from these SVGs.
- **Lockups:** horizontal (`scolia-lockup`) is the default; stacked (`scolia-lockup-stacked`) for square spaces; the mark alone (`scolia-mark`) only where the name is already shown or known (app icon, favicon, avatar).
- **Colour:** `ink` on light grounds, white on dark grounds. Never another colour, gradient, outline or shadow.
- **Clear space:** half the mark's height on every side.
- **Minimum size:** lockup 96px wide on screen (25mm in print); mark 16px.
- **Don't** stretch, tilt or rebuild it, retype the wordmark, or move or resize the book.
- **App icon:** white mark at 58% of an `ink` rounded square (`scolia-app-icon.svg`; export PNGs at 1024, 512, 192 and 180 for stores, the PWA manifest and `apple-touch-icon`).

### Versions

| File | Use |
| --- | --- |
| `scolia-lockup.svg` | Default logo on light grounds (headers, docs, emails) |
| `scolia-lockup-white.svg` | Default logo on dark grounds |
| `scolia-lockup-stacked.svg` | Square spaces (splash screens, social avatars with room) |
| `scolia-mark.svg` / `scolia-mark-white.svg` | Mark alone: favicon, app icon, small avatars |
| `scolia-wordmark.svg` | Name alone, where the mark already appears nearby |
| `scolia-app-icon.svg` | App stores, PWA manifest, home screens |
| `favicon.svg` | Browser tab; switches black/white with the browser theme |

### In the page head

```html
<link rel="icon" href="/brand/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/brand/scolia-app-icon-180.png">
```

The mark's construction: a 100-unit grid, stroke 12, both bowls radius 14, and an open book 24 units wide that shares the S's left edge. The book over the i is 25 × 17.5 units at a font size of 100, centred where the dot was.

## Colour

Two themes, **Light** (first, the fallback) and **Dark**, following the system setting by default with a manual switch, as on OpenCircle. Every token flips; never hard-code black or white.

- **Grounds:** `bg` behind everything, `surface` for raised areas (composer, menus, the dock, attachment cards), `surface-sunken` for filled inputs, tab tracks and quiet buttons.
- **Text:** `ink` for content, `ink-muted` for handles and metadata, `ink-subtle` only for timestamps, counts and placeholders.
- **Lines:** `line` is a hairline divider. Where a border must be seen (outlined button, checkbox), use `line-strong`.
- **The one bold fill:** `inverse` with `on-inverse` text. It marks the main action on a screen and the active navigation item. Use it once per view.
- **Signals:** `accepted` and `danger`, each with a `-soft` background. A signal is always an icon and a word as well, never colour alone.
- **States:** hover and pressed use the `hover` overlay on top of whatever ground is there. Keyboard focus is a 2px `focus` ring with a 2px gap. Behind a dialog or sheet, `scrim` dims the page.

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--bg` | `#fafafa` | `#050506` | Page background behind the feed and every screen. |
| `--surface` | `#ffffff` | `#0f0f11` | Raised areas: composer, dialogs, menus, the dock, attachment cards. |
| `--surface-sunken` | `#efeff1` | `#1a1a1d` | Filled inputs, the segmented-tab track, quiet (secondary) buttons, code blocks. |
| `--hover` | `#0a0a0b0d` | `#ffffff12` | Overlay for hover and pressed states on rows, icon buttons and tabs. Never a resting fill. |
| `--scrim` | `#0a0a0b66` | `#00000099` | Behind dialogs and sheets, dimming the page. Never a fill for anything else. |
| `--ink` | `#0a0a0b` | `#f4f4f5` | Primary text and icons on bg, surface and surface-sunken (15:1 or better in both themes). |
| `--ink-muted` | `#56565c` | `#a6a6ad` | Secondary text: handles, community names, post metadata, helper text. 6:1 or better on every ground. |
| `--ink-subtle` | `#6b6b71` | `#8c8c93` | Timestamps, counts and placeholder text. 4.6:1 minimum; never for sentences. |
| `--line` | `#e4e4e7` | `#232327` | Hairline dividers between posts and around cards. Decorative only: not a control border. |
| `--line-strong` | `#8a8a91` | `#64646c` | Borders that must be seen: outlined buttons, checkboxes, the empty avatar ring (3:1 or better). |
| `--inverse` | `#0a0a0b` | `#f4f4f5` | The one bold fill: primary buttons, the active dock item, selected chips. Flips with the theme. |
| `--on-inverse` | `#ffffff` | `#0a0a0b` | Text and icons on an inverse fill. |
| `--focus` | `#0a0a0b` | `#f4f4f5` | Keyboard focus ring: 2px, offset 2px from the element. |
| `--accepted` | `#13784a` | `#3fcf86` | Signal only: accepted answer, verified file scan. Always paired with an icon and a word. |
| `--accepted-soft` | `#e6f4ec` | `#0f2a1c` | Background of the accepted-answer label. Text on it is accepted. |
| `--danger` | `#c42b23` | `#ff6a60` | Signal only: errors, destructive actions, removed content. |
| `--danger-soft` | `#fbeceb` | `#2e1211` | Background of error messages. Text on it is danger. |

## Typography

Three families, all free under the SIL Open Font License and served from Google Fonts:

- **Bricolage Grotesque** (`--font-display`): headings, the wordmark and big numbers. Bold, slightly quirky grotesque. Never for body text, never below 20px.
- **Onest** (`--font-sans`): everything people read and tap. Posts are 15/22, like X.
- **JetBrains Mono** (`--font-mono`): code, formulas typed as text, file sizes.

The scale is in Tokens: `display-xl`, `display-lg`, `title` (display face), then `post-title`, `body`, `body-strong`, `meta`, `label`, `micro`, `code`. Load the fonts with:

```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&family=Onest:wght@400..700&family=JetBrains+Mono:wght@400;500&display=swap">
```

| Class | Family | Size / line | Weight | Tracking | Use |
| --- | --- | --- | --- | --- | --- |
| `.text-display-xl` | Display (display) | 56px / 60px | 700 | -0.03em | Landing-page hero only. |
| `.text-display-lg` | Display (display) | 40px / 44px | 700 | -0.02em | Page heroes: community and profile headers on desktop. |
| `.text-title` | Display (display) | 24px / 30px | 600 | -0.01em | Screen titles (Home, Library), dialog titles. |
| `.text-post-title` | Text (sans) | 17px / 24px | 600 | 0 | Question titles and resource titles. |
| `.text-body` | Text (sans) | 15px / 22px | 400 | 0 | Post and answer text, everything people read. |
| `.text-body-strong` | Text (sans) | 15px / 22px | 600 | 0 | Display names, emphasis inside posts. |
| `.text-meta` | Text (sans) | 13px / 18px | 400 | 0 | Handles, community names, timestamps, counts. |
| `.text-label` | Text (sans) | 13px / 16px | 500 | 0 | Buttons, tabs, chips. |
| `.text-micro` | Text (sans) | 11px / 14px | 500 | 0.02em | Dock labels and tiny badges only. |
| `.text-code` | Code (mono) | 13px / 20px | 400 | 0 | Inline code, formulas in plain text, file sizes. |

## Spacing, radius and sizes

A 4px grid. Use tokens, never raw numbers.

| Spacing | Value | Use |
| --- | --- | --- |
| `--space-1` | 4px | Icon-to-label gap, tight stacks. |
| `--space-2` | 8px | Gap between meta items; chip padding. |
| `--space-3` | 12px | Avatar-to-content gap in a post. |
| `--space-4` | 16px | Post padding; card padding; feed gutter on mobile. |
| `--space-5` | 20px | Composer padding. |
| `--space-6` | 24px | Section gaps inside a screen. |
| `--space-8` | 32px | Gap between page regions. |
| `--space-12` | 48px | Landing-page section rhythm. |
| `--space-16` | 64px | Landing-page hero padding. |

| Radius | Value | Use |
| --- | --- | --- |
| `--radius-sm` | 8px | Small chips inside cards, code blocks, thumbnails. |
| `--radius-md` | 14px | Attachment and resource cards, inputs inside cards, menus. |
| `--radius-lg` | 22px | Composer, dialogs. |
| `--radius-pill` | 999px | Buttons, tabs, chips, search fields, avatars, the dock tray. Scolia's signature shape. |

| Size | Value | Use |
| --- | --- | --- |
| `--feed-width` | 600px | Maximum width of the main column. |
| `--rail-width` | 72px | Desktop and tablet navigation rail. |
| `--aside-width` | 320px | Right-hand column on wide screens. |
| `--avatar-md` | 40px | Avatar in a post. |
| `--avatar-sm` | 28px | Avatar in replies and lists. |
| `--control-height` | 40px | Buttons, inputs and tabs; 44px touch target with padding. |
| `--dock-height` | 56px | The floating mobile dock. |

| Shadow | Light | Dark | Use |
| --- | --- | --- | --- |
| `--shadow-float` | `0 8px 24px rgba(10,10,11,0.08), 0 1px 2px rgba(10,10,11,0.06)` | `0 8px 24px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.06)` | Floating things only: the dock, menus, dialogs. Never on posts. |

## Layout

Scolia is web-first and responsive, with a 4px spacing grid (`space-1` to `space-16`).

| Width | Navigation | Columns |
| --- | --- | --- |
| Under 640px (phones) | Floating **dock** at the bottom: icon pills on a `surface` tray, `radius-pill`, `shadow-float` | Feed full width, `space-4` gutters |
| 640–1023px (tablets) | Left **rail**, `rail-width` 72px, icons only | Feed centred, max `feed-width` 600px |
| 1024px and up | Rail with labels from 1280px | Feed 600px + `aside-width` 320px column for search, trending communities and suggested questions |

Rules for the feed:

- **Posts are not cards.** A post is a row: `avatar-md`, then name, handle, community and time on one line in `meta`, then the body. Rows are split by `line` hairlines, like Threads.
- **Cards are for things inside posts:** a resource, a linked question, an image. They use `surface`, a `line` border and `radius-md`.
- Replies in a thread connect with a 2px `line` stroke running down from the parent's avatar.
- Keep the action row (reply, insightful, bookmark, share) aligned to the text, not the avatar.

## Shapes, elevation and icons

### Shapes

The pill (`radius-pill`) is Scolia's signature: buttons, tabs, chips, search, avatars and the dock are all fully rounded. Bigger containers soften instead: `radius-md` for cards and `radius-lg` for the composer and dialogs. Nothing is square-cornered except dividers and images inside cards.

### Elevation

Flat by default. Only floating elements (the dock, menus, dialogs) take `shadow-float`. Posts and cards never have shadows; they separate with hairlines and grounds.

### Icons

Use a single outline icon set at 1.75 stroke, 20px in rows and 22px in the dock and rail. [Lucide](https://lucide.dev) (ISC licence) is the recommended set. Icons take `currentColor`, so they follow `ink`, `ink-muted` or `on-inverse`. An active navigation icon sits in an `inverse` pill, as OpenCircle does, rather than switching to a filled version.

## Interaction, motion and the cursor

Things on screen move the way physical things do, as in Apple's software: they come from somewhere, follow your finger and settle. Motion shows where something came from and where it went, never decoration for its own sake. Nothing waits for an animation: the next tap works straight away.

- **Colour:** hover and other colour changes take 120ms with `--ease` (`cubic-bezier(0.2, 0.8, 0.2, 1)`). Colour never springs.
- **Springs:** everything that moves uses one of three springs. As with Apple's, each is set by how long the movement looks and how much it bounces.

  | Spring | Looks like it takes | Bounce | Used for |
  | --- | --- | --- | --- |
  | Smooth | 0.35s | none | Page changes, list items, anything settling into place |
  | Snappy | 0.3s | 0.2 | Presses, sliding pills, menus and dialogs |
  | Bouncy | 0.45s | 0.35 | Moments only, such as reacting to a post or accepting an answer |

  Pages, sheets and lists never overshoot. Real bounce is kept for moments, so it still means something. Components use `spring` from `src/lib/motion.ts`. CSS uses `--spring-smooth`, `--spring-snappy` and `--spring-bouncy` with their `-duration` tokens: `linear()` curves made from the same numbers.
- **Presses:** buttons, chips, post actions, tabs and the compose button sink to 96% while held, and spring back on Snappy when let go. Rail and dock icons sink to 86%. Hovering never moves anything.
- **Page changes:** the new page rises 12px into place on Smooth as the old one fades out in 120ms. The rail, dock and top bar stay still while the current page's pill slides to its new place. Opening a post from a list grows its row into the post page. A new search, or another tab of the same page, changes the content without moving the page.
- **Pills:** the current page's pill in the rail and dock, and the selected tab's pill, slide from item to item on Snappy. The icon or label takes its selected colour as the pill arrives.
- **Menus and dialogs:** a menu grows out of the corner by its button (from 92%), and on a desktop a dialog grows out of the point you tapped (from 90%), both on Snappy. The `scrim` behind a dialog fades in.
- **Sheets:** on a phone, a dialog is a sheet that rises from the bottom edge on Smooth. Pull its handle or title down and it follows your finger: let go past a quarter of its height, or flick it, and it closes; otherwise it springs back. The scrim darkens as the sheet rises and lightens as it's pulled down.
- **Moments:** the only things that bounce. Marking a post Insightful or bookmarking it pops the icon up from half size on Bouncy, with a small burst of eight rays. Counts and vote scores roll to the new number digit by digit, up when it grows and down when it shrinks. An answer accepted while you watch pops its badge and draws its check. Follow stretches into Following as the new word rises in; it changes the moment you tap, before the server answers, and changes back if saving fails. The notification dot springs in.
- **Large titles:** a page's title starts large below the top bar. As you scroll, it shrinks to 80% and fades as it slides under the bar, which shows it in small type instead; on a phone the theme switch makes way. The bar stays at the top, translucent, with the page blurred behind it.
- **Lists:** when a list first loads, its items rise in one after another, 40ms apart (the first eight; the rest arrive with the eighth). A list that's already loaded, as when you come back to a page, appears at once. A new item slides in and the items below make room. A deleted item folds away and the gap closes.
- **Loading:** skeleton rows in `surface-sunken` pills, shaped like the content that is coming, never spinners in the feed. They fade in after 150ms, so quick loads don't flash them.
- **Theme:** switching between light and dark spreads the new theme in a circle from the switch, on Smooth.
- **Reduced motion:** when the system asks for it, nothing slides, grows, springs or bounces. Pages and themes swap at once and pills jump. Menus, dialogs, sheets, list items, rolling numbers and large titles only fade. Presses don't sink, buttons change size at once, and bursts, the drawn check and the custom cursor turn off.

### How motion is built

The reasons are in [ADR 3](adr/0003-motion.md).

- **Motion** (the `motion` package) animates the pills (`layoutId`), list items (`useArrive` and `useArriving` in `src/lib/motion.ts`), menus, dialogs, the sheets' drag, and rolling numbers and labels (`RollingNumber`, `MorphButton`). Use the `m` components, inside the `LazyMotion` in `app/providers.tsx`: Motion's animation code loads after the first page appears, so it doesn't slow the first visit. Until it arrives, anything that would start hidden starts in place (`useMotionReady`), so nothing stays invisible if it fails to load.
- **View transitions** (React's `<ViewTransition>`, on the browser's View Transitions API) animate page changes, the post growing into its page, and the theme circle. Browsers without the API change at once. For an element that grows from one page into the next, give it the same `name` on both pages and a `share` class, and add the transition type inside the same `startTransition` as the navigation, as `PostItem.tsx` does.
- **CSS** springs handle presses, small state changes and the moments: `.sc-pop`, `.sc-burst` (`Burst.tsx`), `.sc-draw`, the notification dot, and `MorphButton`'s width, a CSS transition because a Motion layout animation would leave an inline `transform` that stops the press working. Large titles are scroll-driven animations (`animation-timeline`), so scrolling runs no JavaScript; browsers without them keep the plain title.
- **Dialogs:** render `Modal` (or `ConfirmDialog`) inside `<AnimatePresence>`, with a `key`, so it can leave. It's placed in `<body>`, so no moving list item or page change can shift or clip it.
- **Page titles:** a page's main heading is a `<PageTitle>` (`components/layout/PageTitle.tsx`), which hands its text to the top bar.
- **Fonts:** the Latin files of each font load once the first page has (`src/lib/fonts.ts`). React holds a page change for up to half a second while a font the new page needs is loading, so without this the first visit to a page could stall.
- **Tests** run with animations off (`MotionGlobalConfig.skipAnimations` in `src/test-setup.ts`). `src/app/motion.test.tsx` checks the sliding pills, the theme circle, reduced motion and the CSS durations; `src/app/moments.test.tsx` checks the moments, sheets, the top bar's title and the cursor's spring.

### The cursor

On desktop (fine pointer only), Scolia replaces the arrow with a small `ink` dot and a 32px ring that chases it on Snappy, overshooting a touch before it settles. Over links and buttons the ring grows and fills with `hover`. Over a post or resource card it becomes an `inverse` pill with one word ("Open", "Read", "Download"), an idea taken from plud. The native cursor returns for text fields, on touch screens and when reduced motion is on. The cursor is decoration: every action it hints at is visible without it. The script is under [Implementation](#implementation).

## Accessibility

- Text contrast of 4.5:1 or more in both themes (checked for every text token on every ground). Borders that matter and focus rings reach 3:1.
- Touch targets at least 44px, even when the visible pill is 40px (`control-height`).
- Every icon-only button has an accessible name. Signals are never colour alone.
- Layouts use logical properties (`margin-inline-start`, not `margin-left`) so they mirror for Arabic and other right-to-left scripts.
- Respect user font size: use rem in code, even though tokens are given in px.

## Components

Class names start with `sc-`; their CSS is under [Implementation](#implementation). Each component lists its rules and a reference markup sample.

### Accepted answer and errors

These are the only coloured elements in Scolia, and both always carry an icon and words.

- **Accepted answer:** a pill in `accepted-soft` with `accepted` text and a check, placed above the answer the asker chose. Accepted answers also sort first in the question.
- **Error message:** `danger-soft` box with `danger` text and an alert icon. Say what happened and what to do next.
- Don't use green for likes, success toasts or "online" dots, and don't use red for counts. Everything else stays black and white.

<details><summary>Reference markup</summary>

```html
<div class="sc-col" style="padding:var(--space-4)">
<div><span class="sc-accepted"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.7 2.7L16 9.8"/></svg>Accepted answer</span></div>
<div class="sc-error" role="alert"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5h.01"/></svg><span>Your post couldn't be published. Check your connection and try again.</span></div>
</div>
```

</details>

### Avatar

People are circles; communities are rounded squares (`radius-sm`) in `inverse`, so the two never get confused in a feed.

- Sizes: `avatar-md` 40px in posts, `avatar-sm` 28px in replies and lists, 72px on profile and community headers.
- Without a photo, a person shows up to two initials from their public name or handle on `surface-sunken`. Never generate initials from a private real name.
- Photos are shown in greyscale-friendly framing: a 1px `line` ring keeps them separate from the ground in both themes.
- Communities may use a symbol or one letter in Bricolage Grotesque.
- Give the avatar an accessible name, or hide it when the name is printed next to it.

<details><summary>Reference markup</summary>

```html
<div class="sc-stage" style="padding:var(--space-6) var(--space-4)">
<span class="sc-avatar sc-avatar-lg" role="img" aria-label="Amaka Obi">AO</span>
<span class="sc-avatar" role="img" aria-label="Tunde Bello">TB</span>
<span class="sc-avatar sc-avatar-sm" role="img" aria-label="Zainab Musa">ZM</span>
<span class="sc-avatar sc-avatar-community sc-avatar-lg" role="img" aria-label="Physics community">Φ</span>
<span class="sc-avatar sc-avatar-community" role="img" aria-label="Law community">L</span>
</div>
```

</details>

### Button

Buttons are pills (`radius-pill`, `control-height` 40px) with a verb in sentence case.

- **Primary** (`inverse` fill, `on-inverse` text): the one main action on a screen, such as "Post answer" or "Ask a question". Never two in one view.
- **Quiet** (`surface-sunken`): everyday secondary actions such as "Save draft" or "Follow".
- **Outline** (`line-strong` border): choices that sit next to a primary, such as "Join community" on a community header.
- **Danger** (`danger` fill): destructive actions, and only inside a confirmation dialog.
- **Small** (32px): inside posts, cards and lists.
- **Icon button**: a 40px round target in `ink-muted` that darkens on hover. Always give it an `aria-label`.

States: hover lightens primary to 86% opacity and lays the `hover` overlay on the others; focus shows a 2px `focus` ring with a 2px offset; disabled drops to 40% opacity and keeps the label ("Posting…"). The consumer provides the label, an optional leading 20px icon, and the click handler.

<details><summary>Reference markup</summary>

```html
<div class="sc-col" style="padding:var(--space-4)">
<div class="sc-stage" style="padding:0">
<button class="sc-btn sc-btn-primary" type="button">Post answer</button>
<button class="sc-btn sc-btn-quiet" type="button">Save draft</button>
<button class="sc-btn sc-btn-outline" type="button">Join community</button>
<button class="sc-btn sc-btn-danger" type="button">Delete post</button>
<button class="sc-btn sc-btn-primary" type="button" disabled>Posting…</button>
</div>
<div class="sc-stage" style="padding:0">
<button class="sc-btn sc-btn-primary sc-btn-sm" type="button"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>Ask a question</button>
<button class="sc-btn sc-btn-quiet sc-btn-sm" type="button">Follow</button>
<button class="sc-iconbtn" type="button" aria-label="More options"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/></svg></button>
<button class="sc-iconbtn" type="button" aria-label="Search"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg></button>
</div>
</div>
```

</details>

### Chip

Chips are small pills (28px) for disciplines, interests, filters and profile details.

- **Selectable** (filters, onboarding interests): `surface-sunken`, becoming `inverse` when selected. Use `aria-pressed`.
- **Informational** (institution, year of study on a profile): outlined with `line-strong`, not clickable.
- One or two words. Institution and year are optional; never show an empty chip for a missing detail.

<details><summary>Reference markup</summary>

```html
<div class="sc-col" style="padding:var(--space-4)">
<div class="sc-stage" style="padding:0">
<button class="sc-chip" type="button" aria-pressed="true">Physics</button>
<button class="sc-chip" type="button" aria-pressed="false">Chemistry</button>
<button class="sc-chip" type="button" aria-pressed="false">Law</button>
<button class="sc-chip" type="button" aria-pressed="false">Computer science</button>
<button class="sc-chip" type="button" aria-pressed="false"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>Add interest</button>
</div>
<div class="sc-stage" style="padding:0">
<span class="sc-chip sc-chip-outline">University of Ibadan</span>
<span class="sc-chip sc-chip-outline">Year 2</span>
</div>
</div>
```

</details>

### Composer

The composer is where people write posts, questions and answers: a `surface` panel with `radius-lg`, the author's avatar, a Post/Question switch, a borderless text area at 17px, and a tool bar under a hairline.

- Tools: add image, attach a resource, choose a community (a chip). The primary button ("Post", "Ask", "Answer") is the only `inverse` element and stays disabled until there is text.
- On phones the composer opens as a full-height sheet from the dock's compose button.
- The character count turns `danger` only past the limit.
- Drafts save automatically; leaving with unsaved text asks before discarding.

<details><summary>Reference markup</summary>

```html
<div style="padding:var(--space-4)">
<div class="sc-composer">
<span class="sc-avatar" aria-hidden="true">AO</span>
<div class="sc-composer-main">
<div class="sc-tabs" role="tablist" aria-label="Post type" style="align-self:flex-start">
<button class="sc-tab" role="tab" aria-selected="true" type="button">Post</button>
<button class="sc-tab" role="tab" aria-selected="false" type="button">Question</button>
</div>
<textarea aria-label="Write a post" placeholder="Share something you learned…"></textarea>
<div class="sc-composer-bar">
<button class="sc-iconbtn" type="button" aria-label="Add image"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/></svg></button>
<button class="sc-iconbtn" type="button" aria-label="Attach a resource"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11.5 12 19.5a5 5 0 0 1-7-7l8.5-8.5a3.3 3.3 0 0 1 4.7 4.7L9.7 17.2a1.7 1.7 0 0 1-2.4-2.4L15 7"/></svg></button>
<button class="sc-chip" type="button">Physics</button>
<span class="sc-grow"></span>
<span class="sc-composer-count">0 / 2000</span>
<button class="sc-btn sc-btn-primary sc-btn-sm" type="button">Post</button>
</div>
</div>
</div>
</div>
```

</details>

### Cursor

On desktop, Scolia replaces the arrow with a 6px `ink` dot and a 32px ring that trails slightly behind it. The idea of a cursor that turns into a labelled pill comes from plud.

- **Default:** dot plus outlined ring (1.5px `ink`).
- **Links and buttons** (`data-cursor="link"`): the ring grows to 48px and fills with `hover`.
- **Post and resource cards** (`data-cursor="label"` plus `data-cursor-label`): the ring becomes an 84 × 36px `inverse` pill with one word: "Open", "Read" or "Download". The dot hides.
- **Text fields** (`data-cursor="text"`): the custom cursor hides and the native text cursor shows.
- Only for fine pointers (`pointer: fine`). Off on touch screens and when the system asks for reduced motion; it turns off live if that setting changes.
- It is decoration. Every action it hints at must be visible without it, and keyboard users never depend on it.
- The ring chases the pointer on the Snappy spring (stiffness 305, damping 28, in four small steps a frame), overshoots a touch, settles exactly on the pointer and stops animating.

<details><summary>Reference markup</summary>

```html
<div class="sc-cursor-area" id="area">
<button class="sc-btn sc-btn-primary" type="button" data-cursor="link">Join community</button>
<div class="sc-resource" data-cursor="label" data-cursor-label="Open" style="margin:0;width:240px">
<div class="sc-resource-type"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/></svg>PDF</div>
<div class="sc-resource-main"><div class="sc-resource-title">Week 6 notes</div><div class="sc-resource-meta"><span>2.4 MB</span></div></div>
</div>
<label class="sc-search" data-cursor="text" style="width:200px"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input type="search" placeholder="Type here" aria-label="Example field"></label>
<span class="sc-cursor-ring" id="ring" hidden></span>
<span class="sc-cursor-dot" id="dot" hidden></span>
</div>
```

</details>

### Dock

The dock is the phone navigation: a floating `surface` pill tray (`dock-height` 56px, `shadow-float`) centred above the bottom edge, with a separate round compose button beside it. It replaces a full-width tab bar.

- Five destinations in this order: Home, Search, Communities, Library, Notifications. Profile lives behind the avatar in the top bar.
- The current page sits in an `inverse` pill, which slides to the page you open; the others are `ink-muted` icons.
- New activity shows as a small `ink` dot, never a number. It springs in on Bouncy.
- Keep it 16px above the safe-area inset and hide it while the keyboard is open. Give every item an `aria-label`.
- The compose button is the only `inverse` circle; tapping it opens the Composer as a sheet.

<details><summary>Reference markup</summary>

```html
<div class="sc-stage" style="justify-content:center;padding:var(--space-6)">
<nav class="sc-dock" aria-label="Main">
<div class="sc-dock-tray">
<a class="sc-dock-item" href="#" aria-current="page" aria-label="Home"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/></svg></a>
<a class="sc-dock-item" href="#" aria-label="Search"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg></a>
<a class="sc-dock-item" href="#" aria-label="Communities"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.5-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14.5c2 .4 3.5 2 4 4.5"/></svg></a>
<a class="sc-dock-item" href="#" aria-label="Library"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2 2 2 0 0 0 2 2h13"/></svg></a>
<a class="sc-dock-item" href="#" aria-label="Notifications, new"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 21a2 2 0 0 0 4 0"/></svg><span class="sc-dot"></span></a>
</div>
<button class="sc-dock-compose" type="button" aria-label="New post"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button>
</nav>
</div>
```

</details>

### Post

The post is Scolia's core unit: a row, not a card, separated from the next by a `line` hairline, as on Threads and X.

- **Layout:** `avatar-md` on the left with a `space-3` gap; the meta line (`body-strong` name, then handle, community and time in `meta`); an optional `post-title` for questions; the body in `body`; then the action row.
- **Actions:** reply, **Insightful** (Scolia's reaction, a lightbulb, instead of a heart), bookmark, share. Icons in `ink-subtle`, counts beside them; a pressed action turns `ink` and fills its icon.
- **Threads:** a 2px `line` stroke runs down from the parent's avatar to connect replies.
- **Long posts** clamp at 8 lines with "Show more"; links, code and formulas never overflow the column.
- **Removed posts** keep their place in a thread with a short `ink-muted` note: "Removed for breaking community rules."
- The consumer provides author (name, handle, avatar), community, time, optional title, body, attachments and counts.

<details><summary>Reference markup</summary>

```html
<div class="sc-feed">
<article class="sc-post">
<span class="sc-thread-line" aria-hidden="true"></span>
<span class="sc-avatar" aria-hidden="true">AO</span>
<div class="sc-post-main">
<div class="sc-post-head"><span class="sc-name">Amaka Obi</span><span>@amaka</span><span aria-hidden="true">·</span><a class="sc-post-community" href="#">Physics</a><span aria-hidden="true">·</span><time class="sc-time">2h</time></div>
<h3 class="sc-post-title">Why does entropy always increase in an isolated system?</h3>
<p class="sc-post-body">My textbook says it's "statistically overwhelming" but never explains what that means. Can someone break it down without heavy maths?</p>
<div class="sc-actions">
<button class="sc-action" type="button" aria-label="Reply, 12"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>12</button>
<button class="sc-action" type="button" aria-pressed="true" aria-label="Insightful, 48"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/></svg>48</button>
<button class="sc-action" type="button" aria-label="Bookmark"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg></button>
<button class="sc-action" type="button" aria-label="Share"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5M5 14v6h14v-6"/></svg></button>
</div>
</div>
</article>
<article class="sc-post">
<span class="sc-avatar" aria-hidden="true">TB</span>
<div class="sc-post-main">
<div class="sc-post-head"><span class="sc-name">Tunde Bello</span><span>@tbello</span><span aria-hidden="true">·</span><time class="sc-time">1h</time></div>
<p class="sc-post-body">Think of it as counting. There are far more ways for gas molecules to be spread out than bunched in one corner, so random motion almost always lands in a spread-out state. Boltzmann wrote it as <code>S = k ln W</code>.</p>
<div class="sc-actions">
<button class="sc-action" type="button" aria-label="Reply, 3"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>3</button>
<button class="sc-action" type="button" aria-label="Insightful, 31"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9V16h7v-2.1A6 6 0 0 0 12 3z"/></svg>31</button>
<button class="sc-action" type="button" aria-label="Bookmark"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg></button>
<button class="sc-action" type="button" aria-label="Share"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5M5 14v6h14v-6"/></svg></button>
</div>
</div>
</article>
</div>
```

</details>

### Rail

The rail is the navigation from 640px up, on the left like X. Under 1280px it shows icons only (`rail-width` 72px, labels move to tooltips); from 1280px it shows labels too, as here.

- The wordmark sits at the top in Bricolage Grotesque.
- Each item is a 44px pill row. The current page's icon sits in an `inverse` circle, which slides to the page you open, and its label turns semibold.
- A full-width primary "Post" button closes the list on desktop.
- Use `aria-current="page"` for the current item.

<details><summary>Reference markup</summary>

```html
<nav class="sc-rail" aria-label="Main">
<div class="sc-rail-brand">Scolia</div>
<a class="sc-rail-item" href="#" aria-current="page"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/></svg></span>Home</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg></span>Search</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.5-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><circle cx="17" cy="9" r="2.5"/><path d="M17.5 14.5c2 .4 3.5 2 4 4.5"/></svg></span>Communities</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17h.01"/></svg></span>Questions</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19V5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2 2 2 0 0 0 2 2h13"/></svg></span>Library</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16v-5a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 21a2 2 0 0 0 4 0"/></svg></span>Notifications</a>
<a class="sc-rail-item" href="#"><span class="sc-rail-ico"><svg class="sc-icon sc-icon-lg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4.2-6 8-6s7 2 8 6"/></svg></span>Profile</a>
</nav>
```

</details>

### Resource card

A resource card shows a shared file inside a post or in the Library: `surface`, a `line` border and `radius-md`.

- A file-type tile on the left (icon and format in `code`), the title in one line, then size, pages and scan status in `code` style.
- **Scan status:** "Checking file…" while the malware scan runs (download disabled), then a green `accepted` "Scanned" with a check. Quarantined files are not shown to others; the uploader sees a `danger` message.
- The action is a small quiet "Download" button. Downloads go through the backend, never a raw storage link.

<details><summary>Reference markup</summary>

```html
<div class="sc-col" style="padding:var(--space-4)">
<div class="sc-resource">
<div class="sc-resource-type"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/></svg>PDF</div>
<div class="sc-resource-main">
<div class="sc-resource-title">Thermodynamics lecture notes, week 6</div>
<div class="sc-resource-meta"><span>2.4 MB</span><span aria-hidden="true">·</span><span>18 pages</span><span aria-hidden="true">·</span><span class="sc-scan"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.7 2.7L16 9.8"/></svg>Scanned</span></div>
</div>
<button class="sc-btn sc-btn-quiet sc-btn-sm" type="button">Download</button>
</div>
<div class="sc-resource">
<div class="sc-resource-type"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/></svg>DOCX</div>
<div class="sc-resource-main">
<div class="sc-resource-title">Contract law past questions, 2023</div>
<div class="sc-resource-meta"><span>640 KB</span><span aria-hidden="true">·</span><span>Checking file…</span></div>
</div>
<button class="sc-btn sc-btn-quiet sc-btn-sm" type="button" disabled>Download</button>
</div>
</div>
```

</details>

### Search field

Search is a filled pill (`surface-sunken`, `control-height`) with a leading search icon, placeholder in `ink-subtle`, and a `/` shortcut hint on desktop.

- Placeholder names what can be found: "Search posts, questions, people".
- No border at rest; keyboard focus shows the `focus` ring.
- Other text inputs follow the same filled style but use `radius-md` when they are multi-line.

<details><summary>Reference markup</summary>

```html
<div class="sc-stage">
<label class="sc-search"><svg class="sc-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input type="search" placeholder="Search posts, questions, people" aria-label="Search Scolia"><span class="sc-kbd">/</span></label>
</div>
```

</details>

### Tabs

Segmented tabs switch between views of the same content: the feed ("For you", "Following", "Latest"), search results, or a profile's posts and answers.

- A `surface-sunken` pill track holds the tabs; the selected tab is a `surface` pill with a faint shadow, which slides to the tab you choose. Unselected tabs are `ink-muted` text.
- Two to five tabs, one or two words each. Optional counts sit after the label in `code` style, abbreviated (1.2k).
- "Latest" is the chronological feed and must always be available.
- Use `role="tablist"`, `role="tab"` and `aria-selected`; arrow keys move between tabs.

<details><summary>Reference markup</summary>

```html
<div class="sc-col" style="padding:var(--space-4)">
<div class="sc-tabs" role="tablist" aria-label="Feed">
<button class="sc-tab" role="tab" aria-selected="true" type="button">For you</button>
<button class="sc-tab" role="tab" aria-selected="false" type="button">Following</button>
<button class="sc-tab" role="tab" aria-selected="false" type="button">Latest</button>
</div>
<div class="sc-tabs" role="tablist" aria-label="Search results">
<button class="sc-tab" role="tab" aria-selected="false" type="button">Posts <span class="sc-count">1.2k</span></button>
<button class="sc-tab" role="tab" aria-selected="true" type="button">Questions <span class="sc-count">318</span></button>
<button class="sc-tab" role="tab" aria-selected="false" type="button">Resources <span class="sc-count">54</span></button>
<button class="sc-tab" role="tab" aria-selected="false" type="button">People <span class="sc-count">9</span></button>
</div>
</div>
```

</details>

## Implementation

Copy each block below into its own file in the frontend (suggested paths shown), then import `scolia.css` once at the app entry:

```ts
// src/main.tsx
import "./styles/scolia.css";
```

```css
/* src/styles/scolia.css */
@import url("./fonts.css");
@import url("./tokens.css");
@import url("./base.css");
@import url("./typography.css");
@import url("./components.css");
```

### Themes

Light is the default and dark follows the system. To let people choose, set `document.documentElement.dataset.theme = "dark"` (or `"light"`); delete the attribute to follow the system again.

### `src/styles/fonts.css`

```css
/* Scolia fonts: Bricolage Grotesque (display), Onest (text), JetBrains Mono (code). All SIL Open Font License, served by Google Fonts.
   For self-hosting, swap this for @fontsource packages: @fontsource-variable/bricolage-grotesque, @fontsource-variable/onest, @fontsource/jetbrains-mono. */
@import url("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400..800&family=Onest:wght@400..700&family=JetBrains+Mono:wght@400;500&display=swap");
```

### `src/styles/tokens.css`

```css
/* Scolia design tokens — generated from tokens.json. Edit tokens.json, not this file. */

/* Light is the default. */
:root,
[data-theme="light"] {
  color-scheme: light;
  --bg: #fafafa;
  --surface: #ffffff;
  --surface-sunken: #efeff1;
  --hover: #0a0a0b0d;
  --scrim: #0a0a0b66;
  --ink: #0a0a0b;
  --ink-muted: #56565c;
  --ink-subtle: #6b6b71;
  --line: #e4e4e7;
  --line-strong: #8a8a91;
  --inverse: #0a0a0b;
  --on-inverse: #ffffff;
  --focus: #0a0a0b;
  --accepted: #13784a;
  --accepted-soft: #e6f4ec;
  --danger: #c42b23;
  --danger-soft: #fbeceb;
  --shadow-float: 0 8px 24px rgba(10,10,11,0.08), 0 1px 2px rgba(10,10,11,0.06);
}

/* Dark when set explicitly… */
[data-theme="dark"] {
  color-scheme: dark;
  --bg: #050506;
  --surface: #0f0f11;
  --surface-sunken: #1a1a1d;
  --hover: #ffffff12;
  --scrim: #00000099;
  --ink: #f4f4f5;
  --ink-muted: #a6a6ad;
  --ink-subtle: #8c8c93;
  --line: #232327;
  --line-strong: #64646c;
  --inverse: #f4f4f5;
  --on-inverse: #0a0a0b;
  --focus: #f4f4f5;
  --accepted: #3fcf86;
  --accepted-soft: #0f2a1c;
  --danger: #ff6a60;
  --danger-soft: #2e1211;
  --shadow-float: 0 8px 24px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.06);
}

/* …or when the system prefers dark and no theme has been chosen. */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme]) {
    color-scheme: dark;
    --bg: #050506;
    --surface: #0f0f11;
    --surface-sunken: #1a1a1d;
    --hover: #ffffff12;
    --scrim: #00000099;
    --ink: #f4f4f5;
    --ink-muted: #a6a6ad;
    --ink-subtle: #8c8c93;
    --line: #232327;
    --line-strong: #64646c;
    --inverse: #f4f4f5;
    --on-inverse: #0a0a0b;
    --focus: #f4f4f5;
    --accepted: #3fcf86;
    --accepted-soft: #0f2a1c;
    --danger: #ff6a60;
    --danger-soft: #2e1211;
    --shadow-float: 0 8px 24px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.06);
  }
}

:root {
  /* spacing */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-12: 48px;
  --space-16: 64px;
  /* radius */
  --radius-sm: 8px;
  --radius-md: 14px;
  --radius-lg: 22px;
  --radius-pill: 999px;
  /* size */
  --feed-width: 600px;
  --rail-width: 72px;
  --aside-width: 320px;
  --avatar-md: 40px;
  --avatar-sm: 28px;
  --control-height: 40px;
  --dock-height: 56px;
  --bar-height: 57px; /* the top bar and its hairline */
  /* font families */
  --font-display: "Bricolage Grotesque", "Onest", system-ui, sans-serif;
  --font-sans: "Onest", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, Menlo, Consolas, monospace;
  /* motion */
  --ease: cubic-bezier(0.2, 0.8, 0.2, 1);
  --duration-fast: 120ms;
  --duration-base: 200ms;
  /* springs: the curves of src/lib/motion.ts's springs (visual duration, bounce), each
     ending once it's within 0.5% of where it stops. Use a curve with its duration. */
  --spring-smooth: linear(0, 0.0264, 0.0898, 0.1726, 0.2633, 0.3542, 0.4408, 0.5207, 0.5925, 0.656, 0.7113, 0.759, 0.7997, 0.8341, 0.8631, 0.8874, 0.9076, 0.9244, 0.9383, 0.9497, 0.9591, 0.9668, 0.9731, 0.9782, 0.9824, 0.9858, 0.9886, 0.9908, 0.9926, 0.994, 0.9952, 1);
  --spring-smooth-duration: 500ms; /* 0.35s, no bounce */
  --spring-snappy: linear(0, 0.0367, 0.1253, 0.2404, 0.3641, 0.4848, 0.5954, 0.6922, 0.7737, 0.8401, 0.8925, 0.9326, 0.9623, 0.9835, 0.9978, 1.0069, 1.0122, 1.0146, 1.0152, 1.0145, 1.013, 1.0113, 1.0094, 1.0076, 1.0059, 1.0045, 1);
  --spring-snappy-duration: 420ms; /* 0.3s, bounce 0.2 */
  --spring-bouncy: linear(0, 0.0171, 0.0626, 0.1287, 0.2088, 0.297, 0.3888, 0.4802, 0.5684, 0.6512, 0.727, 0.795, 0.8547, 0.9059, 0.9488, 0.9839, 1.0117, 1.033, 1.0485, 1.0589, 1.0651, 1.0678, 1.0677, 1.0654, 1.0614, 1.0564, 1.0505, 1.0444, 1.0381, 1.032, 1.0262, 1.0208, 1.0159, 1.0116, 1.0079, 1.0047, 1);
  --spring-bouncy-duration: 580ms; /* 0.45s, bounce 0.35 */
}
```

### `src/styles/base.css`

```css
/* Scolia base: page defaults and accessibility. */
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; font-family: var(--font-sans); font-size: 15px; line-height: 22px; background: var(--bg); color: var(--ink); -webkit-font-smoothing: antialiased; }
:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
::selection { background: var(--inverse); color: var(--on-inverse); }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; }
  /* Page changes swap at once: * doesn't reach the browser's view-transition layers. */
  ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; }
}
```

### `src/styles/typography.css`

```css
/* Scolia text styles — one class per style in tokens.json. */
.text-display-xl { font-family: var(--font-display); font-size: 56px; line-height: 60px; font-weight: 700; letter-spacing: -0.03em; }
.text-display-lg { font-family: var(--font-display); font-size: 40px; line-height: 44px; font-weight: 700; letter-spacing: -0.02em; }
.text-title { font-family: var(--font-display); font-size: 24px; line-height: 30px; font-weight: 600; letter-spacing: -0.01em; }
.text-post-title { font-family: var(--font-sans); font-size: 17px; line-height: 24px; font-weight: 600; }
.text-body { font-family: var(--font-sans); font-size: 15px; line-height: 22px; font-weight: 400; }
.text-body-strong { font-family: var(--font-sans); font-size: 15px; line-height: 22px; font-weight: 600; }
.text-meta { font-family: var(--font-sans); font-size: 13px; line-height: 18px; font-weight: 400; }
.text-label { font-family: var(--font-sans); font-size: 13px; line-height: 16px; font-weight: 500; }
.text-micro { font-family: var(--font-sans); font-size: 11px; line-height: 14px; font-weight: 500; letter-spacing: 0.02em; }
.text-code { font-family: var(--font-mono); font-size: 13px; line-height: 20px; font-weight: 400; }
```

### `src/styles/components.css`

```css
/* Scolia components. Every value comes from tokens; class names start with sc-.
   .sc-stage and .sc-col are layout helpers used by the previews. */
.sc-stage { padding: var(--space-4); display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: center; }
.sc-col { display: flex; flex-direction: column; align-items: flex-start; gap: var(--space-3); }
[hidden] { display: none !important; }
.sc-icon { width: 20px; height: 20px; flex: none; stroke: currentColor; fill: none; stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round; }
.sc-icon-lg { width: 22px; height: 22px; }

/* Button */
.sc-btn { display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2); height: var(--control-height); padding: 0 var(--space-5); border-radius: var(--radius-pill); border: 0; font: 500 14px/16px var(--font-sans); cursor: pointer; text-decoration: none; transition: background-color 120ms cubic-bezier(.2,.8,.2,1), opacity 120ms, transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-btn-primary { background: var(--inverse); color: var(--on-inverse); }
.sc-btn-primary:hover { opacity: .86; }
.sc-btn-quiet { background: var(--surface-sunken); color: var(--ink); }
.sc-btn-quiet:hover { box-shadow: inset 0 0 0 999px var(--hover); }
.sc-btn-outline { background: transparent; color: var(--ink); box-shadow: inset 0 0 0 1px var(--line-strong); }
.sc-btn-outline:hover { background: var(--hover); }
.sc-btn-danger { background: var(--danger); color: var(--bg); }
.sc-btn-sm { height: 32px; padding: 0 var(--space-4); font-size: 13px; }
.sc-btn[disabled] { opacity: .4; cursor: not-allowed; }
.sc-iconbtn { display: inline-flex; align-items: center; justify-content: center; width: var(--control-height); height: var(--control-height); border-radius: var(--radius-pill); border: 0; background: transparent; color: var(--ink-muted); cursor: pointer; transition: background-color 120ms, color 120ms, transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-iconbtn:hover { background: var(--hover); color: var(--ink); }
.sc-btn:focus-visible, .sc-iconbtn:focus-visible, .sc-tab:focus-visible, .sc-dock-item:focus-visible, .sc-rail-item:focus-visible, .sc-chip:focus-visible, .sc-search input:focus-visible, .sc-action:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }

/* Tabs (segmented) */
.sc-tabs { display: inline-flex; gap: var(--space-1); padding: var(--space-1); border-radius: var(--radius-pill); background: var(--surface-sunken); }
.sc-tab { position: relative; height: 32px; padding: 0 var(--space-4); border: 0; border-radius: var(--radius-pill); background: transparent; color: var(--ink-muted); font: 500 13px/16px var(--font-sans); cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-2); transition: color 120ms var(--ease); }
.sc-tab:hover { color: var(--ink); }
.sc-tab[aria-selected="true"] { color: var(--ink); }
/* The selected tab's pill slides between tabs (Tabs.tsx); without one, the tab carries it. */
.sc-tab[aria-selected="true"]:not(:has(.sc-tab-pill)), .sc-tab-pill { background: var(--surface); box-shadow: 0 1px 2px rgba(10,10,11,.08); }
.sc-tab-pill { position: absolute; inset: 0; border-radius: var(--radius-pill); }
.sc-tab-label { position: relative; display: inline-flex; align-items: center; gap: var(--space-2); transition: transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-tab .sc-count { font: 400 12px/16px var(--font-mono); color: var(--ink-subtle); }

/* Dock (mobile) */
.sc-dock { display: inline-flex; align-items: center; gap: var(--space-2); }
.sc-dock-tray { display: inline-flex; align-items: center; gap: var(--space-1); height: var(--dock-height); padding: 0 var(--space-2); border-radius: var(--radius-pill); background: var(--surface); box-shadow: var(--shadow-float); }
.sc-dock-item { position: relative; width: 44px; height: 44px; border-radius: var(--radius-pill); border: 0; background: transparent; color: var(--ink-muted); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; transition: color 120ms var(--ease); }
.sc-dock-item:hover { color: var(--ink); background: var(--hover); }
.sc-dock-item[aria-current="page"] { color: var(--on-inverse); transition-delay: 60ms; }
.sc-dock-item[aria-current="page"]:not(:has(.sc-pill)) { background: var(--inverse); }
/* The current item's pill, which slides from item to item (Rail.tsx, Dock.tsx). Icons sit above it. */
.sc-pill { position: absolute; inset: 0; border-radius: var(--radius-pill); background: var(--inverse); }
.sc-dock-item > svg, .sc-rail-ico > svg { position: relative; transition: transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-dot { position: absolute; top: 9px; right: 10px; width: 7px; height: 7px; border-radius: var(--radius-pill); background: var(--ink); box-shadow: 0 0 0 2px var(--surface); animation: sc-pop var(--spring-bouncy-duration) var(--spring-bouncy) both; }
.sc-rail-ico .sc-dot { top: 5px; right: 6px; }
.sc-rail-item[aria-current="page"] .sc-dot, .sc-dock-item[aria-current="page"] .sc-dot { background: var(--on-inverse); box-shadow: 0 0 0 2px var(--inverse); }
/* An item reached from a notification: highlighted briefly, then back to normal. */
.sc-arrived { animation: sc-arrived 2.4s ease-out; }
@keyframes sc-arrived { from { background: var(--hover); } to { background: transparent; } }
.sc-dock-compose { width: var(--dock-height); height: var(--dock-height); border-radius: var(--radius-pill); border: 0; background: var(--inverse); color: var(--on-inverse); display: inline-flex; align-items: center; justify-content: center; box-shadow: var(--shadow-float); cursor: pointer; transition: transform var(--spring-snappy-duration) var(--spring-snappy); }

/* Rail (tablet/desktop) */
.sc-rail { display: flex; flex-direction: column; gap: var(--space-1); padding: var(--space-3) var(--space-2); width: 220px; }
.sc-rail-brand { font: 700 24px/30px var(--font-display); letter-spacing: -0.02em; padding: 0 var(--space-3) var(--space-3); }
.sc-rail-item { display: flex; align-items: center; gap: var(--space-3); height: 44px; padding: 0 var(--space-3); border-radius: var(--radius-pill); color: var(--ink); text-decoration: none; font: 400 15px/20px var(--font-sans); }
.sc-rail-item:hover { background: var(--hover); }
.sc-rail-item[aria-current="page"] { font-weight: 600; }
.sc-rail-item[aria-current="page"] .sc-rail-ico { color: var(--on-inverse); transition-delay: 60ms; }
.sc-rail-item[aria-current="page"] .sc-rail-ico:not(:has(.sc-pill)) { background: var(--inverse); }
.sc-rail-ico { position: relative; width: 36px; height: 36px; margin-inline-start: -8px; border-radius: var(--radius-pill); display: inline-flex; align-items: center; justify-content: center; transition: color 120ms var(--ease); }

/* Avatar */
.sc-avatar { display: inline-flex; align-items: center; justify-content: center; flex: none; width: var(--avatar-md); height: var(--avatar-md); border-radius: var(--radius-pill); background: var(--surface-sunken); color: var(--ink); font: 600 14px/1 var(--font-sans); box-shadow: inset 0 0 0 1px var(--line); overflow: hidden; }
.sc-avatar-sm { width: var(--avatar-sm); height: var(--avatar-sm); font-size: 11px; }
.sc-avatar-lg { width: 72px; height: 72px; font-size: 24px; font-family: var(--font-display); }
.sc-avatar-community { border-radius: var(--radius-sm); background: var(--inverse); color: var(--on-inverse); box-shadow: none; font-family: var(--font-display); }

/* Chip */
.sc-chip { display: inline-flex; align-items: center; gap: var(--space-1); height: 28px; padding: 0 var(--space-3); border-radius: var(--radius-pill); background: var(--surface-sunken); color: var(--ink); font: 500 13px/16px var(--font-sans); border: 0; cursor: pointer; transition: transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-chip:hover { box-shadow: inset 0 0 0 999px var(--hover); }
.sc-chip[aria-pressed="true"] { background: var(--inverse); color: var(--on-inverse); }
.sc-chip-outline { background: transparent; box-shadow: inset 0 0 0 1px var(--line-strong); }
.sc-chip .sc-icon { width: 14px; height: 14px; }

/* Search */
.sc-search { display: flex; align-items: center; gap: var(--space-2); height: var(--control-height); padding: 0 var(--space-4); border-radius: var(--radius-pill); background: var(--surface-sunken); color: var(--ink-subtle); width: 320px; }
.sc-search input { flex: 1; min-width: 0; border: 0; background: transparent; font: 400 15px/20px var(--font-sans); color: var(--ink); border-radius: var(--radius-pill); }
.sc-search input::placeholder { color: var(--ink-subtle); }
.sc-kbd { font: 500 11px/16px var(--font-mono); color: var(--ink-subtle); padding: 0 6px; border-radius: 6px; box-shadow: inset 0 0 0 1px var(--line); }

/* Post */
.sc-feed { position: relative; max-width: var(--feed-width); background: var(--bg); }
.sc-post { display: flex; gap: var(--space-3); padding: var(--space-4); border-bottom: 1px solid var(--line); position: relative; }
.sc-post-main { flex: 1; min-width: 0; }
.sc-post-head { display: flex; align-items: baseline; gap: var(--space-1); flex-wrap: wrap; font: 400 13px/18px var(--font-sans); color: var(--ink-muted); }
.sc-post-head .sc-name { font: 600 15px/20px var(--font-sans); color: var(--ink); }
.sc-post-head .sc-time { color: var(--ink-subtle); }
.sc-post-community { color: var(--ink); font-weight: 500; text-decoration: none; }
.sc-post-title { font: 600 17px/24px var(--font-sans); margin: var(--space-1) 0 0; }
.sc-post-body { font: 400 15px/22px var(--font-sans); margin: var(--space-1) 0 0; overflow-wrap: anywhere; }
.sc-post-body code { font: 400 13px/20px var(--font-mono); background: var(--surface-sunken); padding: 1px 5px; border-radius: 6px; }
.sc-actions { display: flex; gap: var(--space-6); margin-top: var(--space-2); margin-inline-start: -10px; }
.sc-action { display: inline-flex; align-items: center; gap: var(--space-1); height: 32px; padding: 0 10px; border-radius: var(--radius-pill); border: 0; background: transparent; color: var(--ink-subtle); font: 400 13px/16px var(--font-sans); cursor: pointer; transition: transform var(--spring-snappy-duration) var(--spring-snappy); }
.sc-action:hover { background: var(--hover); color: var(--ink); }
.sc-action[aria-pressed="true"] { color: var(--ink); }
.sc-action[aria-pressed="true"] .sc-icon { fill: currentColor; }
.sc-thread-line { position: absolute; inset-inline-start: calc(var(--space-4) + 19px); top: 64px; bottom: 0; width: 2px; background: var(--line); border-radius: 2px; }

/* Resource card */
.sc-resource { display: flex; gap: var(--space-3); align-items: center; padding: var(--space-3); border-radius: var(--radius-md); background: var(--surface); box-shadow: inset 0 0 0 1px var(--line); margin-top: var(--space-3); max-width: 460px; }
.sc-resource-type { width: 44px; height: 52px; border-radius: var(--radius-sm); background: var(--surface-sunken); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; color: var(--ink); font: 600 10px/12px var(--font-mono); flex: none; }
.sc-resource-main { flex: 1; min-width: 0; }
.sc-resource-title { font: 600 15px/20px var(--font-sans); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sc-resource-meta { font: 400 12px/18px var(--font-mono); color: var(--ink-muted); display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; }
.sc-scan { display: inline-flex; align-items: center; gap: 3px; color: var(--accepted); font-family: var(--font-sans); font-weight: 500; }
.sc-scan .sc-icon { width: 14px; height: 14px; }

/* Accepted answer */
.sc-accepted { display: inline-flex; align-items: center; gap: var(--space-1); height: 24px; padding: 0 var(--space-2); border-radius: var(--radius-pill); background: var(--accepted-soft); color: var(--accepted); font: 600 12px/16px var(--font-sans); }
.sc-accepted .sc-icon { width: 14px; height: 14px; }
.sc-error { display: flex; gap: var(--space-2); align-items: flex-start; padding: var(--space-3) var(--space-4); border-radius: var(--radius-md); background: var(--danger-soft); color: var(--danger); font: 500 14px/20px var(--font-sans); max-width: 460px; }

/* Composer */
.sc-composer { max-width: 560px; padding: var(--space-5); border-radius: var(--radius-lg); background: var(--surface); box-shadow: inset 0 0 0 1px var(--line); display: flex; gap: var(--space-3); }
.sc-composer-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: var(--space-3); }
.sc-composer textarea { border: 0; resize: none; background: transparent; color: var(--ink); font: 400 17px/24px var(--font-sans); min-height: 72px; padding: 0; outline: none; }
.sc-composer textarea::placeholder { color: var(--ink-subtle); }
.sc-composer-bar { display: flex; align-items: center; gap: var(--space-1); padding-top: var(--space-3); border-top: 1px solid var(--line); }
.sc-composer-bar .sc-grow { flex: 1; }
.sc-composer-count { font: 400 12px/16px var(--font-mono); color: var(--ink-subtle); margin-inline-end: var(--space-2); }

/* Skeleton. Placeholders fade in after a beat, so quick loads don't flash them. */
.sc-skel { background: var(--surface-sunken); border-radius: var(--radius-pill); height: 12px; animation: sc-fade-in 240ms var(--ease) 150ms both; }
@keyframes sc-fade-in { from { opacity: 0; } }

/* Press: what you tap sinks a little, and springs back on the snappy spring when you let go. */
@media (prefers-reduced-motion: no-preference) {
  .sc-btn:not([disabled]):active, .sc-iconbtn:active, .sc-chip:active, .sc-action:not(:disabled):active, .sc-dock-compose:active, .sc-tab:active .sc-tab-label { transform: scale(.96); transition-duration: 80ms; transition-timing-function: var(--ease); }
  .sc-rail-item:active .sc-rail-ico > svg, .sc-dock-item:active > svg { transform: scale(.86); transition-duration: 80ms; transition-timing-function: var(--ease); }
}

/* Moments, the only place things really bounce (the bouncy spring): reacting to a post or
   bookmarking it pops the icon with a small burst (Burst.tsx), the notification dot springs
   in, and an accepted answer's check draws itself. */
@keyframes sc-pop { from { transform: scale(.5); } }
.sc-pop { animation: sc-pop var(--spring-bouncy-duration) var(--spring-bouncy) both; }
.sc-moment { position: relative; display: inline-flex; }
.sc-burst { position: absolute; inset: 0; pointer-events: none; }
.sc-burst i { position: absolute; top: 50%; left: 50%; width: 2px; height: 5px; margin: -2.5px 0 0 -1px; border-radius: 1px; background: currentColor; animation: sc-ray 480ms var(--ease) both; }
@keyframes sc-ray { from { opacity: 1; transform: rotate(var(--angle)) translateY(-10px) scaleY(1.4); } to { opacity: 0; transform: rotate(var(--angle)) translateY(-18px) scaleY(.4); } }
.sc-draw { stroke-dasharray: 1; stroke-dashoffset: 1; animation: sc-draw 420ms var(--ease) 120ms forwards; }
@keyframes sc-draw { to { stroke-dashoffset: 0; } }
/* Rolling numbers (RollingNumber.tsx): each digit rolls inside its own window. */
.sc-roll { display: inline-flex; font-variant-numeric: tabular-nums; }
.sc-roll-place { position: relative; display: inline-flex; overflow: hidden; }
.sc-roll-digit { display: inline-block; }
/* A label that changes in place (MorphButton.tsx): the pill's width follows on the snappy spring. */
.sc-morph { position: relative; overflow: hidden; white-space: nowrap; transition: background-color 120ms var(--ease), box-shadow 120ms var(--ease), color 120ms var(--ease), opacity 120ms, transform var(--spring-snappy-duration) var(--spring-snappy), width var(--spring-snappy-duration) var(--spring-snappy); }

/* Dialogs (Modal.tsx). On a desktop a dialog grows from where you tapped; on a phone it's a
   sheet that rises from the bottom edge, and pulling its handle or title down closes it. */
.sc-backdrop { position: absolute; inset: 0; background: var(--scrim); }
.sc-dialog { position: relative; display: flex; flex-direction: column; gap: var(--space-4); width: 100%; max-width: 440px; padding: var(--space-5); border-radius: var(--radius-lg); background: var(--surface); box-shadow: var(--shadow-float); }
.sc-sheet { position: relative; display: flex; flex-direction: column; gap: var(--space-4); width: 100%; max-height: 88dvh; overflow-y: auto; overscroll-behavior: contain; padding: var(--space-2) var(--space-5) calc(var(--space-5) + env(safe-area-inset-bottom)); border-radius: var(--radius-lg) var(--radius-lg) 0 0; background: var(--surface); box-shadow: var(--shadow-float); }
.sc-sheet-handle { position: relative; flex: none; align-self: center; width: 36px; height: 5px; margin-bottom: calc(-1 * var(--space-2)); border-radius: var(--radius-pill); background: var(--line-strong); opacity: .6; touch-action: none; cursor: grab; }
.sc-sheet-handle::before { content: ""; position: absolute; inset: -12px -48px; }
.sc-sheet-pull { touch-action: none; }

/* Top bar and large titles (AppShell.tsx, PageTitle.tsx). The bar stays at the top. As a page's
   large title scrolls under it, the title shrinks and fades and the bar shows it instead; on a
   phone the theme switch makes way. Browsers without scroll-driven animations keep the plain title. */
html { scroll-padding-top: var(--bar-height); }
.sc-bar { position: sticky; top: 0; z-index: 10; background: color-mix(in srgb, var(--bg) 84%, transparent); -webkit-backdrop-filter: saturate(1.8) blur(14px); backdrop-filter: saturate(1.8) blur(14px); }
.sc-bar-title { position: absolute; inset-inline: 64px; top: 50%; translate: 0 -50%; margin: 0; text-align: center; font: 600 15px/20px var(--font-sans); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; pointer-events: none; opacity: 0; }
@media (min-width: 640px) { .sc-bar-title { inset-inline: 216px 64px; } }
@supports (animation-timeline: view()) {
  .sc-shell { timeline-scope: --sc-title; }
  .sc-large-title { view-timeline: --sc-title block; view-timeline-inset: var(--bar-height) 0px; transform-origin: 0 100%; animation: sc-title-away linear both; animation-timeline: --sc-title; animation-range: exit-crossing 0% exit-crossing 100%; }
  [dir="rtl"] .sc-large-title { transform-origin: 100% 100%; }
  .sc-bar-title { animation: sc-bar-title-in linear both; animation-timeline: --sc-title; animation-range: exit-crossing 40% exit-crossing 100%; }
  @media (max-width: 639.98px) { .sc-bar-switch { animation: sc-bar-switch-away linear both; animation-timeline: --sc-title; animation-range: exit-crossing 0% exit-crossing 50%; } }
  /* With reduced motion the titles only fade. */
  @media (prefers-reduced-motion: reduce) { .sc-large-title { animation-name: sc-fade-away; } .sc-bar-title { animation-name: sc-fade-up; } }
}
@keyframes sc-title-away { to { opacity: 0; transform: scale(.8); } }
@keyframes sc-bar-title-in { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes sc-bar-switch-away { to { opacity: 0; visibility: hidden; } }
@keyframes sc-fade-away { to { opacity: 0; } }
@keyframes sc-fade-up { from { opacity: 0; } to { opacity: 1; } }
/* With reduced motion: no bursts, and a check that's simply there. */
@media (prefers-reduced-motion: reduce) {
  .sc-burst { display: none; }
  .sc-draw { animation: none; stroke-dashoffset: 0; }
}

/* Page changes (React's <ViewTransition> in AppShell.tsx). The new page rises in on the
   smooth spring as the old one fades. Everything else switches at once, so the rail's and
   dock's pills slide on the live page, and clicks reach the new page straight away. */
::view-transition { pointer-events: none; }
:root:not(.sc-theme-reveal)::view-transition-old(root) { display: none; }
:root:not(.sc-theme-reveal)::view-transition-new(root) { animation: none; }
::view-transition-old(.sc-page-out) { animation: sc-fade-out 120ms var(--ease) both; }
::view-transition-new(.sc-page-in) { animation: sc-page-in var(--spring-smooth-duration) var(--spring-smooth) both; }
@keyframes sc-fade-out { to { opacity: 0; } }
@keyframes sc-page-in { from { opacity: 0; transform: translateY(12px); } }
/* Opening a post from a list: the row grows into the post page (PostItem.tsx). */
::view-transition-group(.sc-morph) { animation-duration: var(--spring-smooth-duration); animation-timing-function: var(--spring-smooth); }
/* Switching theme: the new one spreads out in a circle from the switch (ThemeSwitch.tsx). */
.sc-theme-reveal::view-transition-old(root), .sc-theme-reveal::view-transition-new(root) { animation: none; mix-blend-mode: normal; }

/* Cursor */
/* Set on <html> by cursor.js while the custom cursor shows; !important beats cursor: pointer on controls. */
.sc-cursor-on, .sc-cursor-on *:not(input, textarea) { cursor: none !important; }
.sc-cursor-area { position: relative; height: 100%; min-height: 220px; cursor: none; overflow: hidden; display: flex; gap: var(--space-4); align-items: center; justify-content: center; }
.sc-cursor-area input { cursor: text; }
.sc-cursor-dot, .sc-cursor-ring { position: absolute; left: 0; top: 0; pointer-events: none; border-radius: var(--radius-pill); transform: translate(-50%, -50%); }
.sc-cursor-dot { width: 6px; height: 6px; background: var(--ink); }
.sc-cursor-ring { width: 32px; height: 32px; box-shadow: inset 0 0 0 1.5px var(--ink); display: flex; align-items: center; justify-content: center; font: 500 13px/16px var(--font-sans); color: var(--on-inverse); white-space: nowrap; transition: width var(--spring-snappy-duration) var(--spring-snappy), height var(--spring-snappy-duration) var(--spring-snappy), background-color 200ms, box-shadow 200ms; }
.sc-cursor-ring.is-link { width: 48px; height: 48px; background: var(--hover); box-shadow: inset 0 0 0 1.5px var(--ink-muted); }
.sc-cursor-ring.is-label { width: 84px; height: 36px; background: var(--inverse); box-shadow: none; }
.sc-cursor-area.is-label .sc-cursor-dot, .sc-cursor-area.is-text .sc-cursor-dot, .sc-cursor-area.is-text .sc-cursor-ring { opacity: 0; }
@media (prefers-reduced-motion: reduce) {
  .sc-btn, .sc-iconbtn, .sc-cursor-ring { transition: none; }
}
```

### `src/lib/cursor.js`

```js
/**
 * Scolia custom cursor (desktop, fine pointers only).
 * Usage: import { initScoliaCursor } from "./lib/cursor.js";
 *        const stop = initScoliaCursor();   // call once on app start; stop() removes it
 * Mark elements:  data-cursor="link"   → ring grows over buttons and links
 *                 data-cursor="label" data-cursor-label="Open" → black pill with a word
 *                 data-cursor="text"   → native text cursor
 * Off on touch screens and when the system asks for reduced motion (live).
 * Styles: .sc-cursor-on / .sc-cursor-dot / .sc-cursor-ring in styles/components.css.
 */
export function initScoliaCursor(root = document.body) {
  const fine = window.matchMedia("(pointer: fine)");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const dot = document.createElement("span"); dot.className = "sc-cursor-dot";
  const ring = document.createElement("span"); ring.className = "sc-cursor-ring";
  for (const el of [dot, ring]) { el.setAttribute("aria-hidden", "true"); el.style.position = "fixed"; el.style.zIndex = "9999"; el.hidden = true; }
  root.append(ring, dot);
  // The ring chases the pointer on the snappy spring (0.3s, bounce 0.2): stiffness and damping
  // per second, a damping ratio of 0.8, so it overshoots a touch and settles.
  const STIFFNESS = 305, DAMPING = 28;
  let x = 0, y = 0, rx = 0, ry = 0, vx = 0, vy = 0, last = 0, raf = 0, shown = false;
  const on = () => fine.matches && !reduce.matches;
  const place = (el, px, py) => { el.style.transform = `translate(${px}px, ${py}px) translate(-50%, -50%)`; };
  const loop = (now) => {
    // Four small steps a frame: one big step damps the spring so much it never overshoots.
    const h = Math.min((now - last) / 1000, 1 / 30) / 4; last = now;
    for (let i = 0; i < 4; i++) {
      vx += (STIFFNESS * (x - rx) - DAMPING * vx) * h; vy += (STIFFNESS * (y - ry) - DAMPING * vy) * h;
      rx += vx * h; ry += vy * h;
    }
    const still = Math.abs(x - rx) < 0.1 && Math.abs(y - ry) < 0.1 && Math.abs(vx) < 1 && Math.abs(vy) < 1;
    if (still) { rx = x; ry = y; vx = vy = 0; }
    place(ring, rx, ry);
    raf = still ? 0 : requestAnimationFrame(loop);
  };
  const apply = () => {
    const enabled = on();
    document.documentElement.classList.toggle("sc-cursor-on", enabled);
    if (!enabled) { dot.hidden = ring.hidden = true; shown = false; if (raf) { cancelAnimationFrame(raf); raf = 0; } }
  };
  const move = (e) => {
    if (!on()) return;
    x = e.clientX; y = e.clientY; place(dot, x, y);
    if (!shown) { rx = x; ry = y; vx = vy = 0; place(ring, rx, ry); shown = true; } // appear at the pointer
    const t = e.target.closest?.("[data-cursor]"); const kind = t ? t.getAttribute("data-cursor") : "";
    ring.className = "sc-cursor-ring" + (kind === "link" ? " is-link" : kind === "label" ? " is-label" : "");
    ring.textContent = kind === "label" ? t.getAttribute("data-cursor-label") || "" : "";
    const hideDot = kind === "label" || kind === "text";
    dot.hidden = hideDot; ring.hidden = kind === "text";
    document.documentElement.classList.toggle("sc-cursor-on", kind !== "text");
    if (!raf) { last = performance.now(); raf = requestAnimationFrame(loop); }
  };
  const leave = () => { dot.hidden = ring.hidden = true; shown = false; };
  window.addEventListener("pointermove", move);
  document.addEventListener("pointerleave", leave);
  fine.addEventListener("change", apply); reduce.addEventListener("change", apply);
  apply();
  return () => {
    window.removeEventListener("pointermove", move); document.removeEventListener("pointerleave", leave);
    fine.removeEventListener("change", apply); reduce.removeEventListener("change", apply);
    if (raf) cancelAnimationFrame(raf); dot.remove(); ring.remove(); document.documentElement.classList.remove("sc-cursor-on");
  };
}
```

In React: `useEffect(() => initScoliaCursor(), []);` in the root component.

### Design tokens as JSON

The source values, for tooling or generating other formats.

<details><summary><code>tokens.json</code></summary>

```json
{
 "name": "Scolia",
 "version": 1,
 "color": {
  "themes": [
   {
    "id": "light",
    "name": "Light"
   },
   {
    "id": "dark",
    "name": "Dark"
   }
  ],
  "tokens": [
   {
    "name": "bg",
    "value": {
     "light": "#fafafa",
     "dark": "#050506"
    },
    "usage": "Page background behind the feed and every screen."
   },
   {
    "name": "surface",
    "value": {
     "light": "#ffffff",
     "dark": "#0f0f11"
    },
    "usage": "Raised areas: composer, dialogs, menus, the dock, attachment cards."
   },
   {
    "name": "surface-sunken",
    "value": {
     "light": "#efeff1",
     "dark": "#1a1a1d"
    },
    "usage": "Filled inputs, the segmented-tab track, quiet (secondary) buttons, code blocks."
   },
   {
    "name": "hover",
    "value": {
     "light": "#0a0a0b0d",
     "dark": "#ffffff12"
    },
    "usage": "Overlay for hover and pressed states on rows, icon buttons and tabs. Never a resting fill."
   },
   {
    "name": "scrim",
    "value": {
     "light": "#0a0a0b66",
     "dark": "#00000099"
    },
    "usage": "Behind dialogs and sheets, dimming the page. Never a fill for anything else."
   },
   {
    "name": "ink",
    "value": {
     "light": "#0a0a0b",
     "dark": "#f4f4f5"
    },
    "usage": "Primary text and icons on bg, surface and surface-sunken (15:1 or better in both themes)."
   },
   {
    "name": "ink-muted",
    "value": {
     "light": "#56565c",
     "dark": "#a6a6ad"
    },
    "usage": "Secondary text: handles, community names, post metadata, helper text. 6:1 or better on every ground."
   },
   {
    "name": "ink-subtle",
    "value": {
     "light": "#6b6b71",
     "dark": "#8c8c93"
    },
    "usage": "Timestamps, counts and placeholder text. 4.6:1 minimum; never for sentences."
   },
   {
    "name": "line",
    "value": {
     "light": "#e4e4e7",
     "dark": "#232327"
    },
    "usage": "Hairline dividers between posts and around cards. Decorative only: not a control border."
   },
   {
    "name": "line-strong",
    "value": {
     "light": "#8a8a91",
     "dark": "#64646c"
    },
    "usage": "Borders that must be seen: outlined buttons, checkboxes, the empty avatar ring (3:1 or better)."
   },
   {
    "name": "inverse",
    "value": {
     "light": "#0a0a0b",
     "dark": "#f4f4f5"
    },
    "usage": "The one bold fill: primary buttons, the active dock item, selected chips. Flips with the theme."
   },
   {
    "name": "on-inverse",
    "value": {
     "light": "#ffffff",
     "dark": "#0a0a0b"
    },
    "usage": "Text and icons on an inverse fill."
   },
   {
    "name": "focus",
    "value": {
     "light": "#0a0a0b",
     "dark": "#f4f4f5"
    },
    "usage": "Keyboard focus ring: 2px, offset 2px from the element."
   },
   {
    "name": "accepted",
    "value": {
     "light": "#13784a",
     "dark": "#3fcf86"
    },
    "usage": "Signal only: accepted answer, verified file scan. Always paired with an icon and a word."
   },
   {
    "name": "accepted-soft",
    "value": {
     "light": "#e6f4ec",
     "dark": "#0f2a1c"
    },
    "usage": "Background of the accepted-answer label. Text on it is accepted."
   },
   {
    "name": "danger",
    "value": {
     "light": "#c42b23",
     "dark": "#ff6a60"
    },
    "usage": "Signal only: errors, destructive actions, removed content."
   },
   {
    "name": "danger-soft",
    "value": {
     "light": "#fbeceb",
     "dark": "#2e1211"
    },
    "usage": "Background of error messages. Text on it is danger."
   }
  ]
 },
 "type": {
  "fonts": [],
  "families": {
   "display": "\"Bricolage Grotesque\", \"Onest\", system-ui, sans-serif",
   "sans": "\"Onest\", system-ui, -apple-system, \"Segoe UI\", sans-serif",
   "mono": "\"JetBrains Mono\", ui-monospace, Menlo, Consolas, monospace"
  },
  "groups": [
   {
    "name": "Display",
    "family": "display",
    "styles": [
     {
      "name": "display-xl",
      "fontSize": "56px",
      "lineHeight": "60px",
      "fontWeight": 700,
      "letterSpacing": "-0.03em",
      "usage": "Landing-page hero only.",
      "sample": "Ask anything. Learn together."
     },
     {
      "name": "display-lg",
      "fontSize": "40px",
      "lineHeight": "44px",
      "fontWeight": 700,
      "letterSpacing": "-0.02em",
      "usage": "Page heroes: community and profile headers on desktop.",
      "sample": "Organic Chemistry"
     },
     {
      "name": "title",
      "fontSize": "24px",
      "lineHeight": "30px",
      "fontWeight": 600,
      "letterSpacing": "-0.01em",
      "usage": "Screen titles (Home, Library), dialog titles.",
      "sample": "Library"
     }
    ]
   },
   {
    "name": "Text",
    "family": "sans",
    "styles": [
     {
      "name": "post-title",
      "fontSize": "17px",
      "lineHeight": "24px",
      "fontWeight": 600,
      "usage": "Question titles and resource titles.",
      "sample": "Why does entropy always increase in an isolated system?"
     },
     {
      "name": "body",
      "fontSize": "15px",
      "lineHeight": "22px",
      "fontWeight": 400,
      "usage": "Post and answer text, everything people read.",
      "sample": "Think of it as counting: there are far more disordered arrangements than ordered ones."
     },
     {
      "name": "body-strong",
      "fontSize": "15px",
      "lineHeight": "22px",
      "fontWeight": 600,
      "usage": "Display names, emphasis inside posts.",
      "sample": "Amaka Obi"
     },
     {
      "name": "meta",
      "fontSize": "13px",
      "lineHeight": "18px",
      "fontWeight": 400,
      "usage": "Handles, community names, timestamps, counts.",
      "sample": "@amaka · Physics · 2h"
     },
     {
      "name": "label",
      "fontSize": "13px",
      "lineHeight": "16px",
      "fontWeight": 500,
      "usage": "Buttons, tabs, chips.",
      "sample": "Post answer"
     },
     {
      "name": "micro",
      "fontSize": "11px",
      "lineHeight": "14px",
      "fontWeight": 500,
      "letterSpacing": "0.02em",
      "usage": "Dock labels and tiny badges only.",
      "sample": "Library"
     }
    ]
   },
   {
    "name": "Code",
    "family": "mono",
    "styles": [
     {
      "name": "code",
      "fontSize": "13px",
      "lineHeight": "20px",
      "fontWeight": 400,
      "usage": "Inline code, formulas in plain text, file sizes.",
      "sample": "E = mc^2 · 2.4 MB PDF"
     }
    ]
   }
  ]
 },
 "spacing": {
  "tokens": [
   {
    "name": "space-1",
    "value": "4px",
    "usage": "Icon-to-label gap, tight stacks."
   },
   {
    "name": "space-2",
    "value": "8px",
    "usage": "Gap between meta items; chip padding."
   },
   {
    "name": "space-3",
    "value": "12px",
    "usage": "Avatar-to-content gap in a post."
   },
   {
    "name": "space-4",
    "value": "16px",
    "usage": "Post padding; card padding; feed gutter on mobile."
   },
   {
    "name": "space-5",
    "value": "20px",
    "usage": "Composer padding."
   },
   {
    "name": "space-6",
    "value": "24px",
    "usage": "Section gaps inside a screen."
   },
   {
    "name": "space-8",
    "value": "32px",
    "usage": "Gap between page regions."
   },
   {
    "name": "space-12",
    "value": "48px",
    "usage": "Landing-page section rhythm."
   },
   {
    "name": "space-16",
    "value": "64px",
    "usage": "Landing-page hero padding."
   }
  ]
 },
 "radius": {
  "tokens": [
   {
    "name": "radius-sm",
    "value": "8px",
    "usage": "Small chips inside cards, code blocks, thumbnails."
   },
   {
    "name": "radius-md",
    "value": "14px",
    "usage": "Attachment and resource cards, inputs inside cards, menus."
   },
   {
    "name": "radius-lg",
    "value": "22px",
    "usage": "Composer, dialogs."
   },
   {
    "name": "radius-pill",
    "value": "999px",
    "usage": "Buttons, tabs, chips, search fields, avatars, the dock tray. Scolia's signature shape."
   }
  ]
 },
 "shadow": {
  "tokens": [
   {
    "name": "shadow-float",
    "value": {
     "light": "0 8px 24px rgba(10,10,11,0.08), 0 1px 2px rgba(10,10,11,0.06)",
     "dark": "0 8px 24px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.06)"
    },
    "usage": "Floating things only: the dock, menus, dialogs. Never on posts."
   }
  ]
 },
 "size": {
  "tokens": [
   {
    "name": "feed-width",
    "value": "600px",
    "usage": "Maximum width of the main column."
   },
   {
    "name": "rail-width",
    "value": "72px",
    "usage": "Desktop and tablet navigation rail."
   },
   {
    "name": "aside-width",
    "value": "320px",
    "usage": "Right-hand column on wide screens."
   },
   {
    "name": "avatar-md",
    "value": "40px",
    "usage": "Avatar in a post."
   },
   {
    "name": "avatar-sm",
    "value": "28px",
    "usage": "Avatar in replies and lists."
   },
   {
    "name": "control-height",
    "value": "40px",
    "usage": "Buttons, inputs and tabs; 44px touch target with padding."
   },
   {
    "name": "dock-height",
    "value": "56px",
    "usage": "The floating mobile dock."
   }
  ]
 }
}
```

</details>

## Appendix: logo SVG files

Save each block as the file named in its heading. The wordmark is already converted to outlines, so no font is needed to display it.

### `scolia-mark.svg` — Mark, black

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="16.0 16.0 68.0 70.4" width="272" height="282" role="img" aria-label="Scolia"><title>Scolia</title><g color="#0a0a0b" fill="#0a0a0b"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g></svg>
```

### `scolia-mark-white.svg` — Mark, white

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="16.0 16.0 68.0 70.4" width="272" height="282" role="img" aria-label="Scolia"><title>Scolia</title><g color="#ffffff" fill="#ffffff"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g></svg>
```

### `favicon.svg` — Favicon (follows the browser theme)

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="12 12 76 76" width="32" height="32" role="img" aria-label="Scolia"><title>Scolia</title><style>g{color:#0a0a0b;fill:#0a0a0b}@media (prefers-color-scheme:dark){g{color:#f4f4f5;fill:#f4f4f5}}</style><g><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g></svg>
```

### `scolia-app-icon.svg` — App icon

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024" role="img" aria-label="Scolia"><title>Scolia</title><rect width="1024" height="1024" rx="230" fill="#0a0a0b"/><g transform="translate(225.2 215.0) scale(8.4364) translate(-16.0 -16.0)" color="#ffffff" fill="#ffffff"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g></svg>
```

### `scolia-lockup.svg` — Horizontal lockup, black

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -78.5 360.6 79.9" width="1082" height="240" role="img" aria-label="Scolia"><title>Scolia</title><g color="#0a0a0b" fill="#0a0a0b"><g transform="translate(0 -71.5) scale(1.0156) translate(-16.0 -16.0)"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g><g transform="translate(90.06 0)"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></g></svg>
```

### `scolia-lockup-white.svg` — Horizontal lockup, white

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -78.5 360.6 79.9" width="1082" height="240" role="img" aria-label="Scolia"><title>Scolia</title><g color="#ffffff" fill="#ffffff"><g transform="translate(0 -71.5) scale(1.0156) translate(-16.0 -16.0)"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g><g transform="translate(90.06 0)"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></g></svg>
```

### `scolia-lockup-stacked.svg` — Stacked lockup, black

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 270.5 222.5" width="812" height="668" role="img" aria-label="Scolia"><title>Scolia</title><g color="#0a0a0b" fill="#0a0a0b"><g transform="translate(80.85 0) scale(1.6) translate(-16.0 -16.0)"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g><g transform="translate(0 221.14)"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></g></svg>
```

### `scolia-lockup-stacked-white.svg` — Stacked lockup, white

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 270.5 222.5" width="812" height="668" role="img" aria-label="Scolia"><title>Scolia</title><g color="#ffffff" fill="#ffffff"><g transform="translate(80.85 0) scale(1.6) translate(-16.0 -16.0)"><path d="M78 22 H36 A14 14 0 0 0 36 50 H64 A14 14 0 0 1 64 78 H52" fill="none" stroke="currentColor" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/><path transform="translate(16.0 69.60) scale(0.24)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z" fill="currentColor"/></g><g transform="translate(0 221.14)"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></g></svg>
```

### `scolia-wordmark.svg` — Wordmark, black

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -78.5 270.5 79.9" width="812" height="240" role="img" aria-label="Scolia"><title>Scolia</title><g color="#0a0a0b" fill="#0a0a0b"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></svg>
```

### `scolia-wordmark-white.svg` — Wordmark, white

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -78.5 270.5 79.9" width="812" height="240" role="img" aria-label="Scolia"><title>Scolia</title><g color="#ffffff" fill="#ffffff"><path d="M27.6 1.4000000000000001Q22.3 1.4000000000000001 18.0 0.4Q13.700000000000001 -0.6000000000000001 10.600000000000001 -2.5Q7.5 -4.4 5.6 -7.050000000000001Q3.7 -9.700000000000001 3.1 -13.0L14.100000000000001 -17.5Q14.5 -15.3 16.3 -13.4Q18.1 -11.5 21.150000000000002 -10.350000000000001Q24.200000000000003 -9.200000000000001 28.5 -9.200000000000001Q33.1 -9.200000000000001 35.6 -10.55Q38.1 -11.9 38.1 -14.4Q38.1 -16.3 36.7 -17.4Q35.300000000000004 -18.5 32.6 -19.3Q29.900000000000002 -20.1 26.1 -20.8Q22.400000000000002 -21.700000000000003 18.55 -22.700000000000003Q14.700000000000001 -23.700000000000003 11.450000000000001 -25.5Q8.200000000000001 -27.3 6.15 -30.25Q4.1000000000000005 -33.2 4.1000000000000005 -37.800000000000004Q4.1000000000000005 -42.6 6.700000000000001 -46.2Q9.3 -49.800000000000004 14.3 -51.85000000000001Q19.3 -53.900000000000006 26.5 -53.900000000000006Q33.0 -53.900000000000006 37.900000000000006 -52.150000000000006Q42.800000000000004 -50.400000000000006 45.95 -47.150000000000006Q49.1 -43.900000000000006 50.2 -39.400000000000006L38.5 -35.5Q38.1 -37.9 36.55 -39.7Q35.0 -41.5 32.45 -42.400000000000006Q29.900000000000002 -43.300000000000004 26.5 -43.300000000000004Q22.200000000000003 -43.300000000000004 19.85 -41.900000000000006Q17.5 -40.5 17.5 -38.2Q17.5 -36.300000000000004 19.05 -35.1Q20.6 -33.9 23.400000000000002 -33.15Q26.200000000000003 -32.4 30.0 -31.6Q34.0 -30.8 37.8 -29.75Q41.6 -28.700000000000003 44.650000000000006 -27.0Q47.7 -25.3 49.5 -22.5Q51.300000000000004 -19.700000000000003 51.300000000000004 -15.3Q51.300000000000004 -10.100000000000001 48.5 -6.3500000000000005Q45.7 -2.6 40.400000000000006 -0.6Q35.1 1.4000000000000001 27.6 1.4000000000000001Z M82.30000000000001 1.4000000000000001Q75.5 1.4000000000000001 70.4 -0.6Q65.30000000000001 -2.6 61.900000000000006 -6.2Q58.50000000000001 -9.8 56.80000000000001 -14.750000000000002Q55.10000000000001 -19.700000000000003 55.10000000000001 -25.6Q55.10000000000001 -31.8 56.85000000000001 -36.95Q58.60000000000001 -42.1 62.00000000000001 -45.900000000000006Q65.4 -49.7 70.4 -51.800000000000004Q75.4 -53.900000000000006 81.80000000000001 -53.900000000000006Q88.20000000000002 -53.900000000000006 92.95000000000002 -51.800000000000004Q97.70000000000002 -49.7 100.65 -45.95Q103.60000000000001 -42.2 104.70000000000002 -37.1L91.4 -32.800000000000004Q91.10000000000001 -35.9 89.75 -38.150000000000006Q88.4 -40.400000000000006 86.15 -41.550000000000004Q83.9 -42.7 81.10000000000001 -42.7Q78.2 -42.7 76.1 -41.550000000000004Q74.0 -40.400000000000006 72.55000000000001 -38.25Q71.10000000000001 -36.1 70.35000000000001 -33.05Q69.60000000000001 -30.0 69.60000000000001 -26.200000000000003Q69.60000000000001 -20.8 71.05000000000001 -17.05Q72.5 -13.3 75.35 -11.350000000000001Q78.2 -9.4 82.4 -9.4Q86.4 -9.4 88.80000000000001 -10.95Q91.20000000000002 -12.5 92.35000000000001 -14.950000000000001Q93.5 -17.400000000000002 93.80000000000001 -20.0L106.4 -17.2Q105.9 -13.3 104.25 -9.9Q102.60000000000001 -6.5 99.60000000000001 -4.0Q96.60000000000001 -1.5 92.35000000000001 -0.04999999999999993Q88.10000000000001 1.4000000000000001 82.30000000000001 1.4000000000000001Z M135.4 1.4000000000000001Q127.5 1.4000000000000001 121.5 -1.75Q115.5 -4.9 112.1 -11.05Q108.7 -17.2 108.7 -26.400000000000002Q108.7 -35.6 112.15 -41.7Q115.6 -47.800000000000004 121.65 -50.85000000000001Q127.7 -53.900000000000006 135.4 -53.900000000000006Q143.3 -53.900000000000006 149.35000000000002 -50.800000000000004Q155.4 -47.7 158.85000000000002 -41.55Q162.3 -35.4 162.3 -26.200000000000003Q162.3 -16.900000000000002 158.75 -10.750000000000002Q155.2 -4.6000000000000005 149.14999999999998 -1.6Q143.1 1.4000000000000001 135.4 1.4000000000000001ZM135.9 -9.3Q139.8 -9.3 142.45 -11.100000000000001Q145.1 -12.9 146.45 -16.55Q147.8 -20.200000000000003 147.8 -25.400000000000002Q147.8 -30.900000000000002 146.35000000000002 -34.75Q144.9 -38.6 142.10000000000002 -40.650000000000006Q139.3 -42.7 135.0 -42.7Q131.3 -42.7 128.60000000000002 -40.95Q125.9 -39.2 124.5 -35.550000000000004Q123.1 -31.900000000000002 123.1 -26.6Q123.1 -18.1 126.5 -13.700000000000001Q129.9 -9.3 135.9 -9.3Z M169.5 0.0V-71.5H183.70000000000002V0.0Z M193.9 0.0V-52.5H208.3V0.0Z M230.9 1.4000000000000001Q226.5 1.4000000000000001 223.1 -0.35Q219.7 -2.1 217.8 -5.4Q215.9 -8.700000000000001 215.9 -13.600000000000001Q215.9 -17.900000000000002 217.55 -20.800000000000004Q219.2 -23.700000000000003 222.39999999999998 -25.5Q225.6 -27.3 230.3 -28.5Q235.0 -29.700000000000003 241.0 -30.6Q244.2 -31.1 246.25 -31.55Q248.3 -32.0 249.3 -33.05Q250.3 -34.1 250.3 -36.1Q250.3 -38.900000000000006 248.3 -40.900000000000006Q246.3 -42.900000000000006 242.0 -42.900000000000006Q239.1 -42.900000000000006 236.64999999999998 -41.900000000000006Q234.2 -40.900000000000006 232.45 -38.900000000000006Q230.7 -36.9 229.9 -33.800000000000004L217.2 -37.7Q218.4 -41.800000000000004 220.65 -44.800000000000004Q222.9 -47.800000000000004 226.10000000000002 -49.85000000000001Q229.3 -51.900000000000006 233.4 -52.900000000000006Q237.5 -53.900000000000006 242.3 -53.900000000000006Q250.0 -53.900000000000006 254.85 -51.45Q259.7 -49.0 262.1 -43.85Q264.5 -38.7 264.5 -30.6V-21.6Q264.5 -18.1 264.65 -14.5Q264.8 -10.9 265.05 -7.25Q265.3 -3.6 265.6 0.0H252.9Q252.5 -2.5 252.15 -5.75Q251.8 -9.0 251.6 -12.3H249.8Q248.4 -8.5 245.8 -5.4Q243.2 -2.3000000000000003 239.45 -0.45000000000000007Q235.7 1.4000000000000001 230.9 1.4000000000000001ZM237.0 -9.0Q238.9 -9.0 240.85000000000002 -9.7Q242.8 -10.4 244.65 -11.65Q246.5 -12.9 248.05 -14.8Q249.6 -16.7 250.6 -19.1L250.4 -27.5L252.7 -27.0Q250.9 -25.700000000000003 248.5 -24.950000000000003Q246.1 -24.200000000000003 243.55 -23.800000000000004Q241.0 -23.400000000000002 238.5 -22.900000000000002Q236.0 -22.400000000000002 234.05 -21.6Q232.1 -20.8 230.95 -19.450000000000003Q229.8 -18.1 229.8 -15.700000000000001Q229.8 -12.600000000000001 231.8 -10.8Q233.8 -9.0 237.0 -9.0Z"/><path transform="translate(188.75 -76.75) scale(0.2500)" d="M46 16 C36 7 20 4 5 6 Q0 6.6 0 11 V54 Q0 58.6 5 58 C20 56 36 59 46 68 Z M54 16 C64 7 80 4 95 6 Q100 6.6 100 11 V54 Q100 58.6 95 58 C80 56 64 59 54 68 Z"/></g></svg>
```

## Influences and open questions

- Type: the pairing used by Hushboard (Bricolage Grotesque headings with a clean sans).
- Brand: OpenCircle's strict black and white, pill controls and floating dock.
- Layout: X and Threads, a single column with hairline-separated posts.
- Cursor: plud's pill-shaped cursor label.
- Motion: Apple's interface springs, set by how long they look and how much they bounce; its sheets that you pull down to close; and its large titles that tuck into the top bar.

- Real usage may show the need for a third, high-contrast theme.
- Reputation and badge visuals wait until the reputation rules (architecture section 8.5) are final.
