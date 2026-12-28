# Oxc + Vite+ in a multi-root VS Code workspace

Reproduction for [oxc-vscode#418](https://github.com/oxc-project/oxc-vscode/issues/418).
Two independent projects use the same Vite+ version and intentionally disagree on
formatting and lint rules. The two workspace files differ only in folder order.

- `.` is a non-package parent folder.
- `app` is a non-package folder containing the independent project `app/frontend`.
- `library` is a project directly at a VS Code workspace root.

Keep the parent folders free of package manifests. Install in each project
separately. Use a checkout outside any existing JS workspace.

## Setup

Tested on Linux with Node 24.24.0, pnpm 11.25.0, Vite+ 1.6.0,
Oxlint 1.93.0 and Oxfmt 0.78.0. The original editor report used Oxc 1.64.2.
Use a clean VS Code profile with the Oxc extension enabled and no binary or
config path overrides. Review the files before trusting the workspace.

```sh
(cd library && pnpm install --frozen-lockfile)
(cd app/frontend && pnpm install --frozen-lockfile)
```

## Expected results

| Project | Formatted src/format.ts | Only expected diagnostic in src/lint.ts |
| --- | --- | --- |
| library | `export const message = "hello";` | no-debugger on line 1 |
| app/frontend | `export const message = 'hello'` | no-alert on line 2 |

Both format files start correctly formatted. The lint errors are intentional.
To check the baseline from the repository root, run each command separately.
Both lint commands should exit 1 with the corresponding rule above.

```sh
(cd library && pnpm exec vp fmt --check src && pnpm exec vp lint src/lint.ts)
(cd app/frontend && pnpm exec vp fmt --check src && pnpm exec vp lint src/lint.ts)
```

## Reproduce in VS Code

1. Open `parent-first.code-workspace` in a fresh window. Open the library TypeScript
   files. Check both Oxc output channels for the selected executable and any
   `Package not found in workspace` error. Both servers should start.
2. Close that window and open `library-first.code-workspace`. Check startup again.
3. In each project's `src/format.ts`, replace the line with
   `export const message=  "hello";` and save. Compare the output with the table.
   Use **Format Document With… → Oxfmt** if another formatter is active.
4. Open both `src/lint.ts` files without saving. Compare the Oxc diagnostics in
   Problems with the table. Switch back to the library and repeat to check
   whether the active file changes the result.
5. As a control, open `app/frontend` alone and repeat with Oxfmt selected explicitly.
   Undo edits between runs. The standalone folder does not inherit workspace settings.

For [#457](https://github.com/oxc-project/oxc-vscode/pull/457), also open `app`
alone to isolate nested discovery. For [#384](https://github.com/oxc-project/oxc-vscode/pull/384),
check both directions when switching projects. Record the extension version or
commit, first folder, active file, server path and working directory if logged,
formatted line, and diagnostic rule. Report startup and config behavior separately.

## Optional direct server comparison

Run `python3 probe.py` from the root (Python 3.10+, standard library only).
The probe launches local Vite+ with Node and sends a minimal LSP session over
stdio. It edits documents in memory. It does not load the VS Code extension or
test its discovery logic. It prints observations and does not assert that a bug
must occur. Diagnostics are asynchronous, so missing output is inconclusive.

Observed with the pinned toolchain on Linux:

| Launch | Result |
| --- | --- |
| Library vp from either non-package folder, stdin closed | Both commands exit 1 with a package lookup error before any initialize request |
| Frontend vp from app/frontend, frontend alone | Single quotes, no semicolon, no-alert |
| Library vp from library, folders library / . / app | Both files get double quotes, a semicolon and no-debugger |

The last case misses the frontend's no-alert error and reports an unwanted
no-debugger error. These are direct server results. Run the editor steps above
to evaluate a specific extension build, which may launch different processes
or supply different initialization options.
