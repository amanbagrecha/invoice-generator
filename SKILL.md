---
name: invoice-generator
description: Local invoice manager. List clients and invoices, create or edit invoices, and export any invoice to a PDF file in ~/Fused/Invoices.
approve: [invoice.py, tools.py]
---
# Invoice generator

Invoices are plain JSON files under `~/.fused-render/data/invoice_generator/`
(`settings.json`, `clients/<slug>/client.json`, `clients/<slug>/invoices/<id>.json`,
attachment page images under `clients/<slug>/attachments/<id>/`). The page and
these files share that data. An invoice is found by its id (`inv-…`) or its
number (`FUSED-2026-012`); a client by its slug (`fusedlabs`) or name.

## pdf_export.py
Exports one invoice to a PDF with the same layout, theme and attachment pages as
the page's Download PDF (headless Chrome prints the page's own invoice view).
Reads the invoice; writes only a new PDF file in `dest_dir`, never overwriting
(an existing name gets a `-2`, `-3` suffix). Invoice data is not changed. Needs
Google Chrome, Chromium, Edge or Brave installed (or `CHROME_PATH`).
- Args: `invoice` (str, required: id or number), `client` (str, default "": slug or name, only needed when the number is used by several clients), `dest_dir` (str, default "": `~/Fused/Invoices`, created if missing)
- Returns: `{"path": str (absolute), "size": int (bytes), "size_kb": float, "dir": str, "invoice": str (number), "id": str, "client": str (slug), "client_name": str, "total": float, "currency": str}`
- Example: `{"action":"py","app":"invoice-generator","file":"pdf_export.py","args":{"invoice":"FUSED-2026-012","client":"fusedlabs"}}`

## tools.py
Runs one of the app's MCP tools by name (the same tools `mcp.toml` serves).
What it changes depends on the tool: `get_settings`, `list_clients`,
`list_invoices`, `get_invoice`, `fx_rate` and `export_invoice_pdf` change no
invoice data; `update_settings`, `create_client`, `rename_client`,
`delete_client`, `create_invoice`, `update_invoice`, `duplicate_invoice`,
`delete_invoice`, `attach_file` and `remove_attachment` write or delete
invoice data (deletes cannot be undone).
- Args: `tool` (str, default "list_invoices": one of the tool names above), `args` (dict, default null: that tool's arguments as listed in `mcp.toml`, e.g. `{"client": "fusedlabs", "show": "outstanding"}`)
- Returns: the tool's own result, e.g. for `list_invoices` `{"invoices": [{"client", "client_name", "id", "number", "issue_date", "due_date", "status", "total", "currency", "sent", "sent_date", "paid", "paid_date", "attachments", "modified"}], "total_by_currency": {currency: float}}`
- Example: `{"action":"py","app":"invoice-generator","file":"tools.py","args":{"tool":"get_invoice","args":{"invoice":"FUSED-2026-012"}}}`

## invoice.py
The page's backend: one `action` per call. Read actions (`health`,
`get_settings`, `list_clients`, `list_invoices`, `load_invoice`, `new_invoice`,
`fx_rate`) change nothing; `save_settings`, `create_client`, `rename_client`,
`delete_client`, `save_invoice`, `delete_invoice` and `attach_page` write or
delete files under the data folder. Prefer `tools.py`, which validates input.
- Args: `action` (str, default "health"), `client` (str, default "": slug), `id` (str, default "": invoice id), `name` (str, default ""), `doc` (str, default "": invoice JSON for save_invoice), `settings` (str, default "": settings JSON), `att` (str, default ""), `data` (str, default ""), `base` (str, default ""), `quote` (str, default "")
- Returns: per action, e.g. `list_invoices` → `{"invoices": [{"id", "number", "issue_date", "due_date", "status", "total", "currency", "sent", "paid", ...}]}`, `load_invoice` → `{"doc": {...}, "attach_dir": str}`, `fx_rate` → `{"rate": float, "date": str, "cached": bool}`
- Example: `{"action":"py","app":"invoice-generator","file":"invoice.py","args":{"action":"list_invoices","client":"fusedlabs"}}`
