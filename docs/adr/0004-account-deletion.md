# 4. Deleting an account: closed at once, erased after 30 days

**Status:** accepted and implemented, December 2026.

## Context

GDPR and Nigeria's Data Protection Act give people the right to a copy of their data and to have it erased ([blueprint 10.1](../ARCHITECTURE.md)). Someone under 16 can't hold an account, so a moderator must be able to close one reported as underage ([blueprint 10.2](../ARCHITECTURE.md)).

Erasing an account outright would harm other people. Answers are written for the people who ask; deleting someone's answers would empty threads that others rely on, and break the accepted answer and the reputation it earned. Replies are threaded, and a reply's parent is removed with it (`ON DELETE CASCADE`), so deleting someone's replies would delete everyone else's replies beneath them.

People also delete accounts in a moment of frustration, or someone else does it with their password.

## Decision

- **Deleting closes the account at once.** It needs the password. The account is hidden everywhere and signed out of every session, and an email gives the date it will be erased.
- **It's erased 30 days later**, by the hourly clean-up, one account per transaction. Signing in before then reopens it, and so does resetting the password. A moderator closing an underage account erases it at once.
- **Questions and answers stay**, reassigned to one shared "Deleted account" with no profile, no password and no link. Votes on them give no one points.
- **Posts and replies become placeholders**, as when their author deletes one: the text goes, and so does the post's page, but a reply's place in a thread stays, so other people's replies beneath it keep theirs.
- **Everything else goes with the account:** profile, sessions, follows, blocks, bookmarks, reactions, votes, memberships, reports they made, notifications and reputation. What their votes, reactions and memberships counted is given back first, so other people's scores and counts stay right.
- **Moderation records stay**, because every decision must stay traceable. The moderator, the person who reported and the person who appealed become blank, and an erased appellant's reason is cleared, but the decision and the appeal's outcome remain.
- **Export** is an instant JSON download of everything Scolia holds about the person, from their account page. It's rate limited and never cached.
- The "Deleted account" placeholder is created by the first erasure, not by a migration, so a fresh database or the test suite needs no seed data. Its username has a hyphen, which no one can choose, and it never appears in search or as a profile.

## Consequences

- An account isn't erased the moment its owner asks; the 30 days must be stated in the Privacy Policy before launch. The email and the sign-in notice tell the owner the date.
- The content someone wrote isn't fully erased: questions and answers stay, without their name. That's the usual practice for Q&A sites, and the Privacy Policy must say so.
- Erasure runs only while the service is awake, as with all background work on Render's free plan ([ADR 2](0002-background-jobs.md)). A late erasure is a few hours late, not missed.
- A database backup still holds erased accounts until it expires. Backup retention must be set and stated before launch.
