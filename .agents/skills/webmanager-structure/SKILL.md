---
name: webmanager-structure
description: Organize WebManager source files and define module boundaries when adding, splitting, or moving Python/PySide6, Win32, browser extension, Native Messaging, or packaging code. Use when planning the project's directory layout or a feature that crosses those boundaries.
---

# WebManager project structure

Read [IMPLEMENTATION_PLAN.md](../../../IMPLEMENTATION_PLAN.md) for the current layout and milestone. Read [PLAN.md](../../../PLAN.md) when a boundary decision depends on expected browser behavior. Inspect the files that already own the behavior before proposing a move.

## Place code by responsibility

| Location | Owns |
| --- | --- |
| `src/webmanager/__main__.py` | Desktop startup and dependency wiring. |
| `src/webmanager/ui/` | Qt widgets, user interaction, and updating widgets on the Qt UI thread. |
| `src/webmanager/workspace.py` | The order, identity, and selection of entries on the shared tab bar using Python data and behavior that can run without Qt or Win32. |
| `src/webmanager/windows/` | Browser window discovery, handle validation, attach/detach, and restoration of native window state. |
| `src/webmanager/settings.py` | Durable app preferences and user labels. |
| `src/webmanager/bridge/` | Message schema and validation, local transport, and the separate Native Messaging host entry point. |
| `extension/` | Chromium manifest, browser tab API, and browser-side connection lifecycle. |
| `tests/`, `docs/`, `packaging/` | Automated checks, Windows test results, and build or installer inputs respectively. |

## Maintain the boundaries as the project grows

- Put new behavior in the module that already owns its state. Create a file when the work introduces a distinct responsibility or a separate entry point. Create future milestone folders when the first working code needs them.
- Keep browser session IDs and Windows handles in their own contexts. At the boundary, match the current browser connection and validate the Windows process before attaching. Keep a single attachment and snapshot per native window even when it contains several managed tabs.
- Route widget actions through the window or bridge module that can perform them. Keep Qt UI imports out of the Native Messaging host and keep Win32 calls in `windows/`. The desktop entry point and native host remain independently runnable.
- If a file is moved, follow its imports and references through `pyproject.toml`, browser manifests, launch commands, packaging and tests. Verify the affected entry point and update the plan when the agreed layout changes.
- When asked for a plan, describe which paths will be added or changed, the milestone that needs them, and how the feature will be verified. Keep the working tree at its current shape until the user requests implementation.
