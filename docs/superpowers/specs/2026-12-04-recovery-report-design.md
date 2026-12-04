# Recovery history in the terminal and browser

After a repair, an operator needs to see what SmartConfig changed on that
machine. Both views read the same completed restores in the local store.

## Commands and views

- `sc recovery-log` lists restored paths, times and snapshot IDs, newest first,
  with a unified diff for each restore. A path argument filters the report.
- `sc recovery-log --html` writes a self-contained HTML document to stdout.
  Open the saved file in a browser, choose a file and inspect the before and
  after views. The report works offline. Its controls only navigate the report.
- Display the earlier and restored file states distinctly, including a missing
  file, an empty file, a symlink and a changed mode or owner. Apply the CLI's
  existing secret redaction to both views. Escape file contents for display.
- For new restores, associate the exact pre-restore state with the completed
  restore under the same store transaction. For historical restores lacking
  that association, label comparisons as previous recorded states or mark
  the earlier state unavailable. Never consult today's file as the before state.

## Approaches

The operator chose a local browser report alongside the terminal command.
It requires a browser only and can be read after the machine is offline.
A standalone Ubuntu viewer would require an additional desktop installation.

## Acceptance

Verify text and HTML on a recovery involving multiple files. Cover changed
content, recreation after deletion, empty contents, protected values, HTML
metacharacters and old records. The report should work on a read-only store.
