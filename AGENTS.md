# waybar maintenance

This project packages a pinned upstream Waybar development commit with local
CAVA and menu patches. Keep live HOME settings in the Stow-managed dotfiles
repository.

- Treat the full commit in PKGBUILD, its archive checksum, and the ordered
  _patches list as the maintained source. Do not resolve a moving branch while
  building or fetch dependencies from package functions.
- For an upstream update, follow the update section in README.md. Review the
  candidate, rebase retained patches, and retire upstreamed behavior only after
  its regression tests pass without that local patch.
- Keep patch files focused and apply them with fuzz disabled. Preserve behavior
  that still needs a local patch, including Lua workspace-name quoting.
- Keep PKGBUILD checksums and generated .SRCINFO synchronized. Preserve the
  existing package/provider identity unless renaming is explicitly requested.
- Source or patch updates require source verification, a clean package build
  with upstream tests, and the focused IPC, menu, and CAVA checks described in
  README.md. Choose only relevant checks for documentation-only changes.
- Use an isolated Wayland display for native GTK/GL rendering checks. Report
  framebuffer/property checks separately from interaction, full-bar integration,
  audio response, and real-display verification.
- Installing the package or replacing the running Waybar requires user approval.
- After an authorized rollout, verify the installed upstream-revision file,
  package version, service state, and running executable.
- Do not commit source archives, upstream checkouts, build trees, packages, or
  preview captures. Retain the previous tested archive for rollback.

- Keep this public repository independent of private development history. Apply
  reviewed file snapshots without merging or pushing development-only refs.
