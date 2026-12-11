# Notion limits and transport

Official documentation checked 2026-09-17; recheck when a live error or API change contradicts this snapshot.

| Constraint | Published limit | Helper policy |
| --- | --- | --- |
| Whole JSON request | 500KB, 1,000 total block elements | <=400,000 UTF-8 bytes including wrapper |
| Append children | 100 children per call; at most two nesting levels | <=50 flat blocks per call |
| Rich text text.content | 2,000 characters per object | <=1,800 UTF-16 units per object |
| Arrays, including rich text | 100 entries | small bounded arrays |
| Equation expression | 1,000 characters | preserve long equations as text and attach PDF |
| URL | 2,000 characters | validate; do not silently truncate URLs |
| Source page | No 500KB lifetime page limit implied | Exactly one page per work; repeatedly append <=50 blocks / <=400,000 bytes to the same page |
| Single-part file upload | <=20MiB | <=20MiB single; otherwise 10MiB multipart pieces |
| Workspace file cap | Free 5MiB / paid 5GiB; inspect bot.workspace_limits | Reject oversize; split PDFs by page only if necessary and record ranges |

Text upload batches and binary multipart file uploads are different. Multipart does not circumvent the workspace maximum file size. Read `v1/users/me` for actual `max_file_upload_size_in_bytes` before uploading. On this workspace it was 5,368,709,120 bytes. Do not assume this for other accounts.

Connections currently have 180 requests/minute on most plans and 600 on Business/Enterprise, with additional shared workspace limits. Serialize writes conservatively. Respect Retry-After for 429/529; cap retries. The CLI helper stops on API failures rather than guessing missing retry headers. Resume after the indicated delay. Never blindly retry POST/append after timeout or 5xx; reconcile remote pages/blocks first. GET may be retried safely. 400 needs payload repair; 401/403 needs diagnosis, not repeated retries.

Some multi-member Free workspaces have a lifetime 1,000-block plan limit. Splitting requests or deleting content does not restore it; stop on block_creation restrictions and report the actual condition.

Sources:
- https://developers.notion.com/reference/request-limits
- https://developers.notion.com/reference/patch-block-children
- https://developers.notion.com/guides/data-apis/working-with-files-and-media
- https://developers.notion.com/guides/data-apis/uploading-small-files
- https://developers.notion.com/guides/data-apis/uploading-larger-files
- https://developers.notion.com/reference/workspace-block-limits
