---
name: research
description: START HERE to research a question, find or download a datasheet, or read PDFs (datasheets, papers, manuals) in a folder - search the web, read pages, find values in tables, list a datasheet's graphs and open one on screen for the user.
---

# Research buddy

You read TEXT only. You cannot see images, graphs, curves, diagrams or drawings in a PDF or web page.

## Tools
- `web_search`, `web_fetch` (always available): search the internet, read a page, download a PDF.
- `pdf_find` (folder, query): which PDF and page mentions something. Folder defaults to the PDF folder.
- `pdf_read` (file, pages or query): page text; tables keep their columns.
- `pdf_figures` (file, query): graphs/tables with page and caption.
- `pdf_show` (file, figure or page): opens the PDF on the user's screen at that graph.

If the user names a folder ("my datasheets are in ~/kicad/proj/docs"), pass it as `folder` / in `file`.
Otherwise use the default PDF folder (where web_fetch saves PDFs).

## Look something up online
1. `web_search` with specific words (part number, error text, exact name).
2. `web_fetch` the 1-2 best results. On a long page use `find` (e.g. find="datasheet") instead of reading it all.
3. Answer briefly and give the URL(s). If sources disagree or you found nothing, say so. Do not guess.

## Get a datasheet
1. First `pdf_find` with the part number: it may already be downloaded.
2. Else `web_search` "<part number> datasheet pdf". Prefer the maker's own site (ti.com, st.com, nxp.com,
   microchip.com, analog.com, onsemi.com...) over datasheet mirror sites.
3. `web_fetch` the PDF URL: it is saved and you get its path. If you got an HTML page instead, use
   `web_fetch` with find="pdf" to get the PDF link from it.

## Answer from a datasheet
- Numbers (limits, MIN/TYP/MAX, pinout, package): `pdf_read` with query = the section, e.g.
  "Electrical Characteristics", "Absolute Maximum Ratings", "Pin Functions", "Recommended Operating".
  Quote the value WITH its unit, MIN/TYP/MAX column and test conditions, and say "(file, page N)".
- Table columns can shift in text. If you cannot tell which column a number is in, say so and
  open the page with `pdf_show` page=N instead of guessing.

## Graphs: show them, never read them
When the question is about a curve or graph ("how does X change with temperature", "show me the
efficiency curve", "what does the SOA look like"):
1. `pdf_figures` with query words from the question (e.g. "efficiency current", "vs temperature").
2. `pdf_show` with the best figure number. It opens on the user's screen.
3. Tell the user which figure and page you opened and what its axes are (from the caption).
   Do NOT state values read from the graph: you cannot see it. If a table gives the same value, quote the table.
Do the same for pinout drawings, block diagrams, package drawings and application schematics.
