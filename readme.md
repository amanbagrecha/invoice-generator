# Invoice Generator

![Invoice list for a client with outstanding, paid and draft totals](preview.png)

A local invoice manager. Keep a client book, issue numbered invoices, track
sent and paid status, and print or download a PDF. Every invoice is a plain
JSON file on your disk under `~/.fused-render/data/invoice_generator/`.

- Per-client invoice numbering, line items, tax, discount and FX reference rates.
- Attach PDFs or images. They print as extra A4 pages after the invoice.
- Every invoice row in the list has an **Open** button (the invoice number) and a
  **Download PDF** button. Download PDF saves `<invoice number>.pdf` to
  `~/Fused/Invoices` and shows the file's full path, with Open and Copy path.
  An existing file is never overwritten; a `-2`, `-3` suffix is added instead.
- The editor's **Download PDF** still opens the print dialog, so you can pick
  where to save.
- Pure-stdlib Python backend (`invoice.py`), so there's nothing to install.
  PDF export without the print dialog (`pdf_export.py`) uses an installed
  Google Chrome, Chromium, Edge or Brave in headless mode. It prints the page's
  own invoice view, so the file matches the editor's Download PDF exactly.
- `tools.py` and `mcp.toml` expose the same backend as MCP tools via
  `fused app serve <this folder>`, including `export_invoice_pdf(invoice,
  client="", dest_dir="")`, which returns the saved PDF's path and size.
  `SKILL.md` describes the files bots can call directly.
- The view is kept in the URL: client, list filter, open invoice, open editor
  sections and the My details panel. A copied link reopens exactly that view.

> The first time you attach a PDF, the app fetches pdf.js from
> `cdn.jsdelivr.net` to render it. Your file is never uploaded.
