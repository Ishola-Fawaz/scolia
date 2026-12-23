// The Latin files of Scolia's fonts (styles/fonts.css), fetched once the first page has
// loaded. React holds a page change's view transition for up to half a second while a font
// the new page needs is loading, so the first page to use a font (the mono figures on
// Questions, say) would otherwise freeze for a moment.

/** True when a font's unicode-range takes in the letter A. */
function coversLatin(range: string): boolean {
  return range.split(",").some((part) => {
    const [from = "", to = from] = part.trim().replace(/^U\+/i, "").split("-");
    const start = parseInt(from.replace(/\?/g, "0"), 16);
    const end = parseInt(to.replace(/\?/g, "F"), 16);
    return start <= 0x41 && 0x41 <= end;
  });
}

export function warmFonts() {
  document.fonts.forEach((face) => {
    if (face.status === "unloaded" && coversLatin(face.unicodeRange)) void face.load().catch(() => undefined);
  });
}
