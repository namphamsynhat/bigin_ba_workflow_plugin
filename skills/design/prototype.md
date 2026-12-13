# Prototype

One HTML file per feature. It must open by double-click, with no server and no internet.

## Build rules

- A single `.html` file: inline CSS and JavaScript, no external files, fonts or libraries.
- One `<section>` per screen, one visible at a time. Buttons and links move between screens.
- Each screen has `data-screen="<Screen name>"`. Each element that comes from a requirement has
  `data-source="UC-003 S2"` or `data-source="BR-004"`. An assumed element has `data-source="assumed"`.
- Follow the `platform` in `bigin.md`: a desktop layout for `web`, a phone-width frame for `mobile`.
- Show each state the design file lists (empty, loading, error, success) with a small state switch
  at the top of the screen.
- Use realistic sample data in the client's own terms. Never real names, emails or account numbers.
- Plain look: system font, greys and one accent colour, visible focus. Follow the screen rules in
  [ux.md](ux.md) part 2: one main action per screen, text contrast of 4.5:1 or better, touch
  targets of 44 px or more, a label on every input.
- Build for the conditions in the design's `## Who uses it, and where`.

## Review bar

Add one bar above the screens, for reviewers:

- the design id and version, and a screen picker
- a "Show sources" switch that outlines each element and prints its `data-source` next to it, with
  assumed elements in a different outline
- **feedback notes**, so a review ends as text we can capture:
  - an "Add note" button opens a small box for the screen on view. With "Show sources" on, a click
    on an element starts a note about that element
  - each note keeps the screen name, the state on view, the element's `data-source` if one was
    picked, and the reviewer's words. Notes are kept in `localStorage` under a key that holds the
    design id, and are listed in a panel where each can be edited or removed
  - a "Copy feedback" button puts all notes on the clipboard as plain text, and also shows them in
    a text box to copy by hand if the clipboard is blocked. The text starts with
    `Feedback on <design id> v<version> — <reviewer name, asked once> — <date>`, then one line per
    note: `[<Screen name> · <state> · <data-source or "screen">] <the words>`
  - the reviewer's words are copied as typed. Nothing is sent anywhere: the file stays offline

## Check before you finish

- [ ] Every screen in the design file is in the prototype, and no extra screen exists
- [ ] Every flow line of the design can be clicked through from start to end
- [ ] Every interactive element has a `data-source`
- [ ] A note can be added, is still there after a reload, and "Copy feedback" gives the text
- [ ] The file opens with no console error
