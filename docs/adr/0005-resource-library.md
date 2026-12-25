# 5. The resource library: private storage, checks before sharing, and copyright notices

**Status:** accepted and implemented, December 2026.

## Context

The blueprint asks for a library of shared files ([8.3](../ARCHITECTURE.md), [9](../ARCHITECTURE.md), [10.3](../ARCHITECTURE.md)): private storage, real file-type checks, virus scanning, previews made in a sandbox with no network, quotas, and a notice-and-takedown process with counter-notices, strikes and blocked re-uploads.

Staging runs on Render's free plan: one container with 512 MB of memory and no separate workers ([ADR 2](0002-background-jobs.md)). ClamAV's clamd needs 2 to 3 GB. A container with no network can't be started from inside another on Render.

## Decision

- **Storage.** Files go to a private bucket on any S3-compatible service; staging uses Backblaze B2, whose first 10 GB are free. Requests are signed with AWS Signature Version 4 using the standard library, tested against Amazon's published example, so there's no SDK to install. Development and tests use a folder. Staging and production refuse the folder, and the library stays off until a bucket is set.
- **Uploads pass through the API.** The browser sends the file as the request body while the uploader fills in the form. The API enforces the size limit as the bytes arrive, the quota (500 MB each), the type by name and the checksum against blocked files, then stores it under a random key, never the file's name. Uploads that never become a resource are deleted after an hour. The bucket needs no CORS rules.
- **Downloads** need an account. The API checks access and redirects to a storage link that expires after five minutes and forces a download, or shows an image inline.
- **Checks before anyone else sees a file.** A job on its own queue (`files`, with its own worker thread) fetches the file and inspects it in a child process: its real type from its bytes, and refusals for PDF scripts, launch actions, embedded files and XFA forms, Office macros, ActiveX and old embedded objects, templates or images loaded from the internet, Word DDE fields, zip bombs and huge images. Accepted kinds are PDF, Word, PowerPoint and Excel (without macros), PNG, JPEG, plain text, Markdown and CSV.
- **Photos lose their metadata.** EXIF, XMP, IPTC and comments are removed from JPEGs and PNGs, with only the orientation written back, and anything after the end of the image is dropped. The cleaned file replaces the original.
- **Previews are text.** The inspector records pages, slides or sheets, and the start of a document's text. Images are shown by the browser itself. Nothing is rendered on the server, so there's no PDF renderer or LibreOffice to sandbox.
- **The sandbox, as far as Render allows.** The child process starts with an empty environment (no database, storage or email credentials), in a temporary folder, with Python's isolated mode. On Linux it limits itself to 400 MB of memory, 30 seconds of CPU and no file writes before reading the file, and the parent stops it after 60 seconds. It uses only the standard library and pypdf, which is pure Python. It can't be cut off from the network on Render.
- **Virus scanning is optional.** With `CLAMAV_ADDRESS` set, every file is scanned through clamd's INSTREAM protocol before it's available, and a detection quarantines it. Without it, files that pass Scolia's own checks are labelled "Not virus-scanned", never "Scanned", and the file's page says no scanner runs yet.
- **Copyright notices are separate from moderation.** A public form, with no account needed, records a notice. Admins, not moderators, handle notices. A takedown removes the resource, blocks its checksum, records a strike, notifies the uploader with the claimant's name and claim (never their email address), and emails the claimant. Two strikes stop uploads; three suspend the account (settings). The uploader can send one counter-notice from the decision page; it goes to the claimant, and an admin can then put the resource back, which withdraws the strike and unblocks the file.

## Consequences

- Before a public launch, a virus scanner must run somewhere with the memory it needs, and file inspection should move to a container with no network, a read-only file system and its own queue, as the blueprint describes. Both are configuration: `CLAMAV_ADDRESS`, and `python -m app.worker files` in that container.
- Old versions stay in a B2 bucket unless its lifecycle keeps only the last one, which the deployment guide asks for. Otherwise deleted files, and photos' originals, would remain there.
- Documents keep their own properties, such as an author's name. The upload form says so; removing them would mean rewriting each format.
- The Copyright Policy explaining the process, the counter-notice wording and the 10 working days before restoring all need a lawyer's review. If Scolia relies on US DMCA safe harbour, a designated agent must be registered with the US Copyright Office.
- Notices and counter-notices are kept after a resource or account is erased, as the record of why a file was blocked.
