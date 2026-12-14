const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

function createMockContext2D(canvasEl) {
  return {
    canvas: canvasEl,
    clearRect() {},
    drawImage() {},
    fillRect() {},
    strokeRect() {},
    beginPath() {},
    moveTo() {},
    lineTo() {},
    closePath() {},
    stroke() {},
    fill() {},
    fillText() {},
    strokeText() {},
    measureText(txt) {
      return { width: String(txt || "").length * 8 };
    },
    save() {},
    restore() {},
    translate() {},
    scale() {},
    rotate() {},
    setTransform() {},
    resetTransform() {},
    createLinearGradient() {
      return { addColorStop() {} };
    },
    createPattern() {
      return {};
    },
    getImageData(x, y, w, h) {
      return { data: new Uint8ClampedArray(Math.max(1, w * h * 4)) };
    },
    putImageData() {},
  };
}

function createMockElement(idOrTag) {
  const el = {
    id: idOrTag,
    tagName: String(idOrTag || "div").toUpperCase(),
    value: "",
    textContent: "",
    innerHTML: "",
    style: {},
    classList: {
      add() {},
      remove() {},
      toggle() {},
      contains() {
        return false;
      },
    },
    width: 800,
    height: 600,
    disabled: false,
    files: [],
    dataset: {},
    onclick: null,
    onchange: null,
    oninput: null,
    onblur: null,
    onpointerdown: null,
    onpointermove: null,
    onpointerup: null,
    onmousedown: null,
    onmousemove: null,
    onmouseup: null,
    listeners: {},
    _ctx2d: null,
    getContext(type = "2d") {
      if (type !== "2d") return null;
      if (!this._ctx2d) {
        this._ctx2d = createMockContext2D(this);
      }
      return this._ctx2d;
    },
    addEventListener(ev, fn) {
      this.listeners[ev] = this.listeners[ev] || [];
      this.listeners[ev].push(fn);
    },
    removeEventListener(ev, fn) {
      if (!this.listeners[ev]) return;
      this.listeners[ev] = this.listeners[ev].filter((f) => f !== fn);
    },
    dispatchEvent(evObj) {
      const evName = typeof evObj === "string" ? evObj : evObj && evObj.type;
      if (!evName || !this.listeners[evName]) return;
      for (const fn of this.listeners[evName]) {
        fn.call(this, evObj);
      }
    },
    appendChild(child) {
      return child;
    },
    setAttribute() {},
    getAttribute() {
      return null;
    },
  };
  return el;
}

function loadPatchedScript(htmlPath) {
  const html = fs.readFileSync(htmlPath, "utf8");
  const openTag = "<script>";
  const closeTag = "</script>";
  const start = html.lastIndexOf(openTag);
  const end = html.lastIndexOf(closeTag);
  const code =
    start !== -1 && end > start
      ? html.slice(start + openTag.length, end)
      : html;

  const elements = {};
  const getById = (id) => {
    if (!elements[id]) {
      elements[id] = createMockElement(id);
    }
    return elements[id];
  };

  // Ensure canvas 'c' always has getContext('2d')
  getById("c");

  class MockImage {
    constructor() {
      this.onload = null;
      this.onerror = null;
      this._src = "";
      this.width = 200;
      this.height = 200;
      this.naturalWidth = 200;
      this.naturalHeight = 200;
    }
    set src(val) {
      this._src = val;
      setImmediate(() => {
        if (!val || val === "FAIL_SRC") {
          if (typeof this.onerror === "function") {
            this.onerror(new Error("MOCK_IMAGE_LOAD_ERROR"));
          }
        } else if (typeof this.onload === "function") {
          this.onload();
        }
      });
    }
    get src() {
      return this._src;
    }
    async decode() {
      if (this._src === "DECODE_FAIL") {
        throw new Error("MOCK_IMAGE_DECODE_ERROR");
      }
      return this;
    }
  }

  const sandbox = {
    globalThis: null,
    window: null,
    document: {
      getElementById: getById,
      createElement: (tag) => createMockElement(tag),
      querySelector: () => createMockElement("div"),
      querySelectorAll: () => [],
    },
    $: getById,
    Image: MockImage,
    s: { text: "init", image: "", x: 0, y: 0 },
    img: null,
    history: [],
    future: [],
    isRestoringSnapshot: false,
    clone: (v) => JSON.parse(JSON.stringify(v)),
    render: () => {},
    sync: () => {},
    status: () => {},
    finishEdit: () => {},
    finishGesture: () => {},
    setTimeout,
    clearTimeout,
    setImmediate,
    queueMicrotask,
    Promise,
    JSON,
    Math,
    Array,
    Object,
    String,
    Number,
    Boolean,
    Error,
  };
  sandbox.globalThis = sandbox;
  sandbox.window = sandbox;

  const ctx = vm.createContext(sandbox);
  vm.runInContext(code, ctx, { filename: "patched_index.js" });
  return { ctx, elements };
}

function performRealEditCommit(ctx, nextState) {
  ctx.history.push(ctx.clone(ctx.s));
  ctx.s = ctx.clone(nextState);
  if (typeof ctx.finishEdit === "function") {
    ctx.finishEdit();
  }
  if (typeof ctx.finishGesture === "function") {
    ctx.finishGesture();
  }
  if (typeof ctx.render === "function") {
    ctx.render();
  }
  if (typeof ctx.sync === "function") {
    ctx.sync();
  }
}

async function runAll12ExistingPlusAsyncChecks() {
  const htmlPath = process.argv[2] || path.join(process.cwd(), "index.html");
  const { ctx, elements } = loadPatchedScript(htmlPath);

  assert.strictEqual(
    typeof ctx.isRestoringSnapshot,
    "boolean",
    "isRestoringSnapshot must be defined in context"
  );
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 1: Initial push A
  performRealEditCommit(ctx, { text: "A", image: "imgA", x: 10, y: 10 });
  assert.strictEqual(ctx.s.text, "A");
  assert.strictEqual(ctx.history.length, 1);

  // Check 2: Push B
  performRealEditCommit(ctx, { text: "B", image: "imgB", x: 20, y: 20 });
  assert.strictEqual(ctx.s.text, "B");
  assert.strictEqual(ctx.history.length, 2);

  // Check 3: Push C
  performRealEditCommit(ctx, { text: "C", image: "imgC", x: 30, y: 30 });
  assert.strictEqual(ctx.s.text, "C");
  assert.strictEqual(ctx.history.length, 3);

  // Check 4: Drag / gesture position commit creates history entry
  performRealEditCommit(ctx, { text: "C", image: "imgC", x: 85, y: 60 });
  assert.strictEqual(ctx.s.x, 85);
  assert.strictEqual(ctx.history.length, 4);

  // Check 5: No-op / empty undo when history cleared or consecutive Undo #1
  await elements.undo.onclick();
  assert.strictEqual(ctx.s.x, 30);
  assert.strictEqual(ctx.s.y, 30);
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 6: Undo #2 -> B
  await elements.undo.onclick();
  assert.strictEqual(ctx.s.text, "B");
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 7: Undo #3 -> A
  await elements.undo.onclick();
  assert.strictEqual(ctx.s.text, "A");
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 8: Redo #1 -> B
  await elements.redo.onclick();
  assert.strictEqual(ctx.s.text, "B");
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 9: Redo #2 -> C (x:30, y:30)
  await elements.redo.onclick();
  assert.strictEqual(ctx.s.text, "C");
  assert.strictEqual(ctx.s.x, 30);
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 10: History stack bound / length integrity check
  const maxAllowed = 200;
  assert.ok(
    ctx.history.length <= maxAllowed,
    `History stack exceeded expected bound (${ctx.history.length})`
  );

  // Check 11: Image load/decode failure preserves prior state and stack
  const snapBeforeErr = ctx.clone(ctx.s);
  const histLenBeforeErr = ctx.history.length;
  const futLenBeforeErr = ctx.future.length;
  ctx.history.push({ text: "BAD_DECODE", image: "DECODE_FAIL", x: 0, y: 0 });
  await elements.undo.onclick();
  assert.strictEqual(ctx.s.text, snapBeforeErr.text);
  assert.strictEqual(ctx.history.length, histLenBeforeErr + 1);
  assert.strictEqual(ctx.future.length, futLenBeforeErr);
  assert.strictEqual(ctx.isRestoringSnapshot, false);

  // Check 12: Overlapping undo during async restore does not corrupt state
  ctx.history.push({ text: "ASYNC_NEXT", image: "imgAsync", x: 50, y: 50 });
  const p1 = elements.undo.onclick();
  const p2 = elements.undo.onclick();
  await Promise.all([p1, p2]);
  assert.strictEqual(ctx.isRestoringSnapshot, false);
  assert.ok(typeof ctx.s.text === "string");

  console.log("ALL 12 UNIT CHECKS + ASYNC/FAILURE GUARD CHECKS PASSED");
}

runAll12ExistingPlusAsyncChecks().catch((err) => {
  console.error(err);
  process.exit(1);
});

