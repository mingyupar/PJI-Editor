import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_SHA256 = (
    "718e6dc20c54f9fe51c94e06c870ed5556c79a929ff572338126f6a599f7a7ae"
)
MARKER = "/* __AI_B_HISTORY_ATOMIC_V8__ */"

PATCH_JS = (
    MARKER
    + r"""
var historyQueue = Promise.resolve();
var isRestoringSnapshot = false;

if (typeof globalThis !== "undefined") {
  globalThis.isRestoringSnapshot = false;
}

function setRestoring(val) {
  isRestoringSnapshot = Boolean(val);
  if (typeof globalThis !== "undefined") {
    globalThis.isRestoringSnapshot = isRestoringSnapshot;
  }
}

function enqueueHistory(fn) {
  const next = historyQueue.then(() => fn(), () => fn());
  historyQueue = next.catch(() => {});
  return next;
}

function decodeImageAsync(src) {
  if (!src) return Promise.resolve(null);
  return new Promise((resolve, reject) => {
    const im = new Image();
    const cleanup = () => {
      im.onload = null;
      im.onerror = null;
    };
    im.onload = () => {
      cleanup();
      if (typeof im.decode === "function") {
        im.decode().then(
          () => resolve(im),
          (err) => reject(err || new Error("IMAGE_DECODE_FAILED"))
        );
      } else {
        resolve(im);
      }
    };
    im.onerror = (err) => {
      cleanup();
      reject(err || new Error("IMAGE_LOAD_FAILED"));
    };
    im.src = src;
  });
}

async function applySnapshotAtomic(nextState, commitFn) {
  const prevS = clone(s);
  const prevImg = img;
  const prevHistory = clone(history);
  const prevFuture = clone(future);
  setRestoring(true);
  try {
    const decoded =
      nextState && nextState.image ? await decodeImageAsync(nextState.image) : null;
    s = clone(nextState);
    img = decoded;
    if (typeof commitFn === "function") {
      commitFn();
    }
    if (typeof render === "function") render();
    if (typeof sync === "function") sync();
    return true;
  } catch (err) {
    s = prevS;
    img = prevImg;
    history = prevHistory;
    future = prevFuture;
    if (typeof render === "function") render();
    if (typeof sync === "function") sync();
    if (typeof status === "function") {
      status("스냅샷 복원에 실패해 이전 상태와 이력을 유지했습니다.", true);
    }
    return false;
  } finally {
    setRestoring(false);
  }
}

async function apply(next, commitFn = null) {
  return enqueueHistory(() => applySnapshotAtomic(next, commitFn));
}
"""
)

UNDO_JS = r"""$('undo').onclick = () => enqueueHistory(async () => {
  if (isRestoringSnapshot) return;
  if (typeof finishEdit === "function") finishEdit();
  if (typeof finishGesture === "function") finishGesture();
  if (!history.length) return;
  const target = history[history.length - 1];
  const current = clone(s);
  await applySnapshotAtomic(target, () => {
    history.pop();
    future.push(current);
  });
});"""

REDO_JS = r"""$('redo').onclick = () => enqueueHistory(async () => {
  if (isRestoringSnapshot) return;
  if (typeof finishEdit === "function") finishEdit();
  if (typeof finishGesture === "function") finishGesture();
  if (!future.length) return;
  const target = future[future.length - 1];
  const current = clone(s);
  await applySnapshotAtomic(target, () => {
    future.pop();
    history.push(current);
  });
});"""


def find_brace_span(text: str, start_pos: int) -> tuple[int, int, int]:
  open_idx = text.find("{", start_pos)
  if open_idx == -1:
    raise ValueError("Opening brace not found")
  depth = 0
  single = False
  double = False
  tmpl = False
  esc = False
  idx = open_idx
  while idx < len(text):
    c = text[idx]
    if esc:
      esc = False
    elif c == "\\":
      esc = True
    elif single:
      if c == "'":
        single = False
    elif double:
      if c == '"':
        double = False
    elif tmpl:
      if c == "`":
        tmpl = False
    else:
      if c == "'":
        single = True
      elif c == '"':
        double = True
      elif c == "`":
        tmpl = True
      elif c == "{":
        depth += 1
      elif c == "}":
        depth -= 1
        if depth == 0:
          close_idx = idx
          end_idx = idx + 1
          if end_idx < len(text) and text[end_idx] == ";":
            end_idx += 1
          return open_idx, close_idx, end_idx
    idx += 1
  raise ValueError("Unbalanced braces")


def add_restore_guard(script: str, open_idx: int, close_idx: int) -> str:
  inner = script[open_idx + 1 : close_idx]
  if "if (isRestoringSnapshot) return;" in inner:
    return script
  return (
      script[: open_idx + 1]
      + "\n  if (isRestoringSnapshot) return;\n"
      + inner
      + script[close_idx:]
  )


def guard_existing_functions(script: str) -> tuple[str, list[str]]:
  guarded: list[str] = []
  func_pattern = re.compile(
      r"(?:^|[^$\w])(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{"
  )
  keywords_to_guard = {
      "finishedit",
      "finishgesture",
      "commit",
      "pushhistory",
      "recordhistory",
      "handlesubmit",
      "handlefile",
      "handleupload",
      "onpointerdown",
      "onpointermove",
      "onpointerup",
      "onmousedown",
      "onmousemove",
      "onmouseup",
      "ontouchstart",
      "ontouchmove",
      "ontouchend",
      "resetstate",
      "applytemplate",
      "selecttemplate",
  }

  matches = list(func_pattern.finditer(script))
  for m in reversed(matches):
    fname = m.group(1)
    if fname.lower() not in keywords_to_guard:
      continue
    pos = m.start()
    while pos < len(script) and script[pos] not in ("a", "f"):
      pos += 1
    try:
      open_idx, close_idx, _ = find_brace_span(script, pos)
      before = script
      script = add_restore_guard(script, open_idx, close_idx)
      if script != before and fname not in guarded:
        guarded.append(fname)
    except ValueError:
      continue

  # Guard existing element event handlers for text input, file upload, reset, and template actions
  handler_patterns = [
      r"\$\(['\"](?:msg|text|title|subtitle|file|upload|reset|clear)['\"]\)\s*\.(?:onclick|onchange|oninput|onblur)\s*=",
      r"\$\(['\"](?:msg|text|title|subtitle|file|upload|reset|clear)['\"]\)\s*\.addEventListener\s*\(\s*['\"](?:input|change|blur|click)['\"]\s*,",
  ]
  for pat in handler_patterns:
    for m in reversed(list(re.finditer(pat, script))):
      try:
        open_idx, close_idx, _ = find_brace_span(script, m.start())
        before = script
        script = add_restore_guard(script, open_idx, close_idx)
        if script != before and "dom-handlers" not in guarded:
          guarded.append("dom-handlers")
      except ValueError:
        continue

  return script, sorted(set(guarded))


def replace_apply(script: str) -> tuple[str, bool]:
  m = re.search(
      r"(?:^|[^$\w])(?:async\s+)?function\s+apply\s*\([^)]*\)\s*\{",
      script,
  )
  if not m:
    return script, False
  pos = m.start()
  while pos < len(script) and script[pos] not in ("a", "f"):
    pos += 1
  _, _, end_idx = find_brace_span(script, pos)
  return script[:pos] + PATCH_JS + script[end_idx:], True


def replace_onclick(script: str, btn_id: str, replacement: str) -> tuple[str, bool]:
  m = re.search(
      r"\$\(['\"]" + re.escape(btn_id) + r"['\"]\)\s*\.onclick\s*=\s*",
      script,
  )
  if not m:
    return script, False
  _, _, end_idx = find_brace_span(script, m.start())
  return script[: m.start()] + replacement + script[end_idx:], True


def check_js_temp_file(script: str) -> tuple[bool, str]:
  node_exe = shutil.which("node")
  if not node_exe:
    return False, "node not found"
  tmp_file = None
  try:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".js", delete=False
    ) as tf:
      tf.write(script)
      tmp_file = tf.name
    proc = subprocess.run(
        [node_exe, "--check", tmp_file],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
      return False, (proc.stderr or proc.stdout or "syntax error").strip()
    return True, "node --check OK"
  finally:
    if tmp_file and os.path.exists(tmp_file):
      try:
        os.remove(tmp_file)
      except OSError:
        pass


def main():
  target = Path(sys.argv[1] if len(sys.argv) > 1 else "index.html").resolve()
  if not target.exists():
    print(f"Missing target file: {target}", file=sys.stderr)
    sys.exit(1)

  raw_bytes = target.read_bytes()
  actual_sha = hashlib.sha256(raw_bytes).hexdigest()
  if actual_sha != EXPECTED_SHA256:
    print(
        f"SHA-256 mismatch: expected={EXPECTED_SHA256}, actual={actual_sha}",
        file=sys.stderr,
    )
    sys.exit(2)

  html_text = raw_bytes.decode("utf-8")
  if MARKER in html_text:
    print("Already patched.")
    sys.exit(0)

  script_open = html_text.rfind("<script>")
  script_close = html_text.rfind("</script>")
  if script_open == -1 or script_close == -1 or script_close <= script_open:
    print("<script> block not found.", file=sys.stderr)
    sys.exit(3)

  backup_file = target.with_name(f"{target.name}.bak.b")
  shutil.copy2(target, backup_file)

  prefix = html_text[: script_open + len("<script>")]
  body = html_text[script_open + len("<script>") : script_close]
  suffix = html_text[script_close:]

  updated_body, ok_apply = replace_apply(body)
  updated_body, ok_undo = replace_onclick(updated_body, "undo", UNDO_JS)
  updated_body, ok_redo = replace_onclick(updated_body, "redo", REDO_JS)
  updated_body, guarded = guard_existing_functions(updated_body)

  if not (ok_apply and ok_undo and ok_redo):
    shutil.copy2(backup_file, target)
    print(
        f"Replace failed (apply={ok_apply}, undo={ok_undo}, redo={ok_redo}). Restored backup.",
        file=sys.stderr,
    )
    sys.exit(4)

  if (
      MARKER not in updated_body
      or "applySnapshotAtomic" not in updated_body
      or "isRestoringSnapshot" not in updated_body
  ):
    shutil.copy2(backup_file, target)
    print("Post-replace check failed. Restored backup.", file=sys.stderr)
    sys.exit(5)

  syntax_ok, syntax_msg = check_js_temp_file(updated_body)
  if not syntax_ok:
    shutil.copy2(backup_file, target)
    print(f"JS syntax check failed: {syntax_msg}. Restored backup.", file=sys.stderr)
    sys.exit(6)

  out_bytes = (prefix + updated_body + suffix).encode("utf-8")
  target.write_bytes(out_bytes)
  print(f"Backup: {backup_file}")
  print(f"Guarded: {', '.join(guarded) if guarded else 'none'}")
  print(f"Syntax: {syntax_msg}")
  print(f"New SHA-256: {hashlib.sha256(out_bytes).hexdigest()}")


if __name__ == "__main__":
  main()

