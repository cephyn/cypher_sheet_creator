# Cypher Column Flow Design

## Problem

The Traveling Preacher sheet currently renders to three pages, with page two's
left column empty. `_add_cyphers()` groups its section heading with the first
entry using a `KeepTogether` whose first entry is itself a `KeepTogether`.
ReportLab reports an oversized sentinel height for the nested wrapper. When the
group follows a spacer, it advances to the next frame instead of using the
available left column.

## Design

Flatten only the first Cyphers group into the section heading, first cypher
heading, and its description. Their existing `keepWithNext` styles preserve the
header/content grouping without nesting `KeepTogether`. Keep later cypher
entries grouped as before.

This preserves the document's ordinary two-column flow and allows long sheets
to continue onto more pages; it does not impose a page-count cap.

## Verification

Add a focused regression test using synthetic or tracked fixture data, not the
untracked input folder. Verify the affected layout uses both columns on the
continuation page and that the Traveling Preacher reproduction fits on two
pages. Run the focused test and generate the supplied PDF with debug metrics to
confirm no layout exception or whitespace regression.
