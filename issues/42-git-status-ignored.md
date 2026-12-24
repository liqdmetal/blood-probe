**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
git init -q r && cd r && printf '*.o\nbuild/\n' > .gitignore && git add . && git commit -qm i
mkdir -p new build/empty objs; echo 1 > new/f; echo 1 > new/x.o; echo 1 > objs/y.o
git status --porcelain --ignored -unormal
```

Call `git.status` on it with `git.status.Options { include_ignored: true, recurse_untracked_dirs: false }`. The new test in the patch does a comparison like this against the `git` command.

**Expected vs actual**

| git 2.47.1 | `pkg/git` |
|---|---|
| `?? new/` | `?? new/f` |
| `!! new/x.o` | `!! new/x.o` |
| `!! objs/` | `!! objs/y.o` |
| | `!! build/` |

`pkg/git` expands both directories, and it lists `build/`, which has no files in it. The comments on `Options` map these two fields to `--ignored` and to the collapsed `dir/` form of `-unormal`. Either option alone works.

**Cause**

`handle_untracked_dirent` and `walk_untracked_fallback` in `pkg/git/status.blood` collapse an untracked directory only when `include_ignored` is off. An ignored directory is reported without checking that it holds a file.

**Tested**

- `blood test pkg/git`: 96 of 96 with this patch alone at 13e6d06a, and 97 of 97 at 9dff1fc1 together with a topological-order patch I'm reporting separately. The new test fails without the source change.
- 120 random repositories with nested `.gitignore` files, negated rules, nested repositories, symlinks and empty directories: no differences from git for `-unormal --ignored`, `-uall --ignored`, `-unormal`, `-uall` and `-uno`.

One combination still differs, before and after the patch: with `include_untracked: false` and `include_ignored: true`, `pkg/git` lists ignored paths, while `git status -uno --ignored` prints nothing. The comments treat the two options as independent, so that may be on purpose.

**Patch**

```diff
--- a/pkg/git/git_tests.blood
+++ b/pkg/git/git_tests.blood
@@ -1818,3 +1818,34 @@
         }
     }
 }
+
+test "differential status: -unormal --ignored collapses untracked and all-ignored directories" {
+    provide { std.sys.SystemEnv, std.sys.SystemFs, std.sys.SystemProcess, std.sys.SystemStdio } {
+        let tmp: std.r#test.TempDir = std.r#test.TempDir.with_prefix("blood-git-igcollapse")?
+        defer std.r#test.TempDir.close_quiet(move tmp)
+        let d: str = std.path.join(tmp.path(), "repo")
+        std.sys.Fs.make_dir_all(d)?
+        let _ = git_ok(d, ["init", "-q", "-b", "main"])?
+        write_rel(d, ".gitignore", "*.o\nign/\n")?
+        write_rel(d, "src/a.c", "a\n")?
+        let _ = git_ok(d, ["add", "."])?
+        let _ = git_ok_dated(d, ["commit", "-q", "-m", "init"], "1700100250 +0000")?
+
+        write_rel(d, "new/f", "1\n")?
+        write_rel(d, "new/sub/g", "1\n")?
+        write_rel(d, "mixed/f", "1\n")?
+        write_rel(d, "mixed/x.o", "1\n")?
+        write_rel(d, "mixed/objs/deep/y.o", "1\n")?
+        write_rel(d, "mixed/ign/z", "1\n")?
+        write_rel(d, "only/x.o", "1\n")?
+        write_rel(d, "only/sub/y.o", "1\n")?
+        write_rel(d, "src/new/f", "1\n")?
+        write_rel(d, "ign/z", "1\n")?
+        std.sys.Fs.make_dir_all(std.path.join(d, "src/ign/empty"))?
+        std.sys.Fs.make_dir_all(std.path.join(d, "mixed/sub/ign"))?
+        std.sys.Fs.make_dir_all(std.path.join(d, "empty/dir"))?
+        assert_status_parity(d, git.status.Options { include_ignored: true, recurse_untracked_dirs: false }, ["status", "--porcelain=v1", "-unormal", "--ignored", "--no-renames"])?
+        assert_status_parity(d, git.status.Options { include_ignored: true }, ["status", "--porcelain=v1", "-uall", "--ignored", "--no-renames"])?
+        assert_status_parity(d, git.status.Options { recurse_untracked_dirs: false }, ["status", "--porcelain=v1", "-unormal", "--no-renames"])?
+    }
+}
--- a/pkg/git/status.blood
+++ b/pkg/git/status.blood
@@ -665,7 +665,7 @@
             let dir_ignored: bool = parent_ignored
                 || (options.respect_ignore && ig.ignored_bytes(rel_buf.view_of(), walk.EntryKind.Dir))
             if dir_ignored && (!options.include_ignored || !options.recurse_untracked_dirs) {
-                if options.include_ignored {
+                if options.include_ignored && dir_has_any_file(join_child_abs(abs_dir, leaf, is_win), depth + 1u64) {
                     extra.push(Entry {
                         path: if rel_dir.len() == 0u64 { "${leaf}/" } else { "${rel_dir}/${leaf}/" },
                         index: IndexState.Unchanged,
@@ -676,11 +676,13 @@
             }
             let child_abs: str = join_child_abs(abs_dir, leaf, is_win)
             let child_rel: str = if rel_dir.len() == 0u64 { leaf } else { "${rel_dir}/${leaf}" }
-            if !options.recurse_untracked_dirs && !options.include_ignored {
+            if !options.recurse_untracked_dirs {
                 // Match Git dir.c: in -unormal mode, a directory shadowing a tracked file entry
                 // of the same path is not emitted as `?? dir/` (only -uall lists files inside it).
                 if ix.find(rel_buf.view_of()) is .Some(_) { return }
-                if dir_has_any_unignored_file(child_abs, child_rel, mut ig, options, depth + 1u64)? {
+                if options.include_ignored {
+                    push_collapsed_dir(child_abs, child_rel, mut ig, options, depth + 1u64, mut extra)?
+                } else if dir_has_any_unignored_file(child_abs, child_rel, mut ig, options, depth + 1u64)? {
                     extra.push(Entry {
                         path: "${child_rel}/", index: IndexState.Unchanged,
                         worktree: WorktreeState.Untracked, conflict: ConflictState.None,
@@ -755,7 +757,7 @@
                 let has_tracked: bool = ix.has_dir_prefix(child_rel)
                 let ignored: bool = parent_ignored || (options.respect_ignore && ig.ignored_bytes(child_rel, walk.EntryKind.Dir))
                 if ignored && !has_tracked && (!options.include_ignored || !options.recurse_untracked_dirs) {
-                    if options.include_ignored {
+                    if options.include_ignored && dir_has_any_file(child_abs, depth + 1u64) {
                         extra.push(Entry {
                             path: "${child_rel}/", index: IndexState.Unchanged,
                             worktree: WorktreeState.Ignored, conflict: ConflictState.None,
@@ -763,8 +765,10 @@
                     }
                     continue
                 }
-                if !has_tracked && !options.recurse_untracked_dirs && !options.include_ignored {
-                    if dir_has_any_unignored_file(child_abs, child_rel, mut ig, options, depth + 1u64)? {
+                if !has_tracked && !options.recurse_untracked_dirs {
+                    if options.include_ignored {
+                        push_collapsed_dir(child_abs, child_rel, mut ig, options, depth + 1u64, mut extra)?
+                    } else if dir_has_any_unignored_file(child_abs, child_rel, mut ig, options, depth + 1u64)? {
                         extra.push(Entry {
                             path: "${child_rel}/", index: IndexState.Unchanged,
                             worktree: WorktreeState.Untracked, conflict: ConflictState.None,
@@ -796,6 +800,104 @@
     }
 }
 
+/// Whether `abs_dir` holds any file, symlink, or nested repository (Git never reports empty
+/// directories, ignored or not).
+priv fn dir_has_any_file(abs_dir: str, depth: u64) -> bool needs { std.sys.Fs } {
+    if depth > MAX_WALK_DEPTH { return false }
+    let dir_entries: Vec<std.sys.DirEntry> = try { std.sys.Fs.list(abs_dir)? } catch { std.sys.IoError { .. } => return false }
+    for de in dir_entries {
+        if de.name == ".git" || de.kind is std.sys.FileKind.File || de.kind is std.sys.FileKind.Symlink { return true }
+    }
+    let flavor: std.path.PathFlavor = std.path.host_flavor()
+    for de in dir_entries {
+        if de.name == "." || de.name == ".." || !(de.kind is std.sys.FileKind.Dir) { continue }
+        if dir_has_any_file(std.path.join_in(flavor, abs_dir, de.name), depth + 1u64) { return true }
+    }
+    false
+}
+
+/// What an untracked directory holds, for `-unormal --ignored` collapsing.
+@derive(Eq, Copy)
+priv enum DirContent {
+    Empty
+    OnlyIgnored
+    HasUntracked
+}
+
+/// `-unormal --ignored`: reports untracked directory `rel_dir` as one `?? dir/` line plus the
+/// ignored paths inside it, or as one `!! dir/` line when everything inside is ignored.
+priv fn push_collapsed_dir(
+    abs_dir: str, rel_dir: str, mut ig: walk.Ignore, options: Options, depth: u64, mut extra: Vec<Entry>,
+) needs { std.sys.Fs } fails { std.sys.IoError } {
+    let worktree: WorktreeState = match collect_ignored_in(abs_dir, rel_dir, mut ig, options, depth, mut extra)? {
+        .Empty => return,
+        .OnlyIgnored => WorktreeState.Ignored,
+        .HasUntracked => WorktreeState.Untracked,
+    }
+    if worktree is .Untracked && !options.include_untracked { return }
+    extra.push(Entry {
+        path: "${rel_dir}/", index: IndexState.Unchanged, worktree, conflict: ConflictState.None,
+    })
+}
+
+/// Appends the ignored paths below untracked `rel_dir`, collapsing all-ignored subdirectories.
+/// Appends nothing when `rel_dir` itself holds only ignored files, since the caller collapses it.
+priv fn collect_ignored_in(
+    abs_dir: str, rel_dir: str, mut ig: walk.Ignore, options: Options, depth: u64, mut extra: Vec<Entry>,
+) -> DirContent needs { std.sys.Fs } fails { std.sys.IoError } {
+    if depth > MAX_WALK_DEPTH { return DirContent.Empty }
+    let dir_entries: Vec<std.sys.DirEntry> = try { std.sys.Fs.list(abs_dir)? } catch { std.sys.IoError { .. } => return DirContent.Empty }
+    let has_gitignore: bool = false
+    for de in dir_entries {
+        if de.name == ".git" { return DirContent.HasUntracked }
+        if de.name == ".gitignore" && de.kind is std.sys.FileKind.File { has_gitignore = true }
+    }
+    let mark: (u64, u64) = ig.mark()
+    defer ig.rewind(mark)
+    if options.respect_ignore && has_gitignore {
+        load_gitignore_in(abs_dir, rel_dir, mut ig)?
+    }
+    let flavor: std.path.PathFlavor = std.path.host_flavor()
+    let ignored_paths: Vec<Entry> = []
+    let any_ignored: bool = false
+    let any_untracked: bool = false
+    for de in dir_entries {
+        if de.name == "." || de.name == ".." { continue }
+        let child_rel: str = "${rel_dir}/${de.name}"
+        let ignored: Option<str> = match de.kind {
+            .File | .Symlink => {
+                if options.respect_ignore && ig.ignored_bytes(child_rel, walk.EntryKind.File) {
+                    Option<str>.Some { value: child_rel }
+                } else {
+                    any_untracked = true
+                    .None
+                }
+            },
+            .Dir => {
+                let child_abs: str = std.path.join_in(flavor, abs_dir, de.name)
+                let content: DirContent = if options.respect_ignore && ig.ignored_bytes(child_rel, walk.EntryKind.Dir) {
+                    if dir_has_any_file(child_abs, depth + 1u64) { DirContent.OnlyIgnored } else { DirContent.Empty }
+                } else {
+                    collect_ignored_in(child_abs, child_rel, mut ig, options, depth + 1u64, mut ignored_paths)?
+                }
+                if content is .HasUntracked { any_untracked = true }
+                if content is .OnlyIgnored { Option<str>.Some { value: "${child_rel}/" } } else { .None }
+            },
+            .Other => .None,
+        }
+        if ignored is .Some(path) {
+            any_ignored = true
+            ignored_paths.push(Entry {
+                path: path.clone(), index: IndexState.Unchanged,
+                worktree: WorktreeState.Ignored, conflict: ConflictState.None,
+            })
+        }
+    }
+    if !any_untracked { return if any_ignored { DirContent.OnlyIgnored } else { DirContent.Empty } }
+    for e in ignored_paths { extra.push(e.clone()) }
+    DirContent.HasUntracked
+}
+
 /// Returns true if an untracked directory contains at least one non-ignored file (so empty or
 /// all-ignored directories are not reported as untracked in `-unormal` mode, matching Git).
 priv fn dir_has_any_unignored_file(
```
