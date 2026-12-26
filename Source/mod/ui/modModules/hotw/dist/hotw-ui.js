// Hands on the Wheel (HOTW)
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
const an = window.Vue, {
  ref: d,
  reactive: Cu,
  readonly: Mu,
  shallowRef: Su,
  triggerRef: xu,
  customRef: Vu,
  toRef: $u,
  toRefs: Bu,
  computed: K,
  watch: Je,
  watchEffect: Eu,
  watchPostEffect: Pu,
  watchSyncEffect: Au,
  onMounted: pa,
  onBeforeMount: Hu,
  onBeforeUnmount: ha,
  onUnmounted: Ru,
  onUpdated: Tu,
  onBeforeUpdate: Iu,
  onActivated: Lu,
  onDeactivated: Fu,
  onErrorCaptured: Nu,
  defineComponent: qa,
  defineAsyncComponent: Uu,
  h: Oe,
  nextTick: Ma,
  provide: Xt,
  inject: Aa,
  getCurrentInstance: tn,
  createApp: Ou,
  toRaw: Du,
  unref: e,
  isRef: qu,
  isReactive: zu,
  isReadonly: ju,
  isProxy: Wu,
  openBlock: b,
  createElementBlock: _,
  createBlock: _e,
  createVNode: i,
  createElementVNode: n,
  createBaseVNode: Ku,
  createCommentVNode: le,
  createTextVNode: U,
  createStaticVNode: Gu,
  createSlots: kt,
  resolveComponent: Ju,
  resolveDirective: Yu,
  resolveDynamicComponent: Xu,
  withDirectives: we,
  withCtx: k,
  withModifiers: ln,
  withKeys: Qu,
  withScopeId: Zu,
  pushScopeId: er,
  popScopeId: ar,
  renderList: Sa,
  renderSlot: rt,
  Fragment: ta,
  toDisplayString: s,
  normalizeClass: fe,
  normalizeStyle: wa,
  normalizeProps: tr,
  guardReactiveProps: lr,
  mergeProps: nr,
  vShow: Oa,
  vModelText: nn,
  vModelCheckbox: or,
  vModelRadio: ir,
  vModelSelect: sr,
  vModelDynamic: ur,
  Transition: rr,
  TransitionGroup: dr,
  Teleport: on,
  KeepAlive: cr,
  Suspense: vr,
  useSlots: hr,
  useAttrs: fr,
  markRaw: br,
  effectScope: mr,
  getCurrentScope: gr,
  onScopeDispose: pr
} = an, Lt = d({ selected: "auto", locale: "en-US", languages: [], messages: {} });
function Qt(u) {
  u != null && u.messages && (Lt.value = u);
}
function a(u, j) {
  if (typeof u != "string") return u;
  const m = Lt.value.messages, T = u.replace(/^.*?\.lua:\d+:\s*/, ""), B = m[u] || m[T] || u;
  return j ? B.replace(/\{(\w+)\}/g, (w, y) => j[y] ?? w) : B;
}
function sn() {
  return Lt;
}
function Zt(u) {
  const j = u.authors || String(u.author || "").split("|").map((m) => m.trim()).filter(Boolean);
  return new Intl.ListFormat(Lt.value.locale.replaceAll("_", "-"), { style: "long", type: "conjunction" }).format(j);
}
const tl = {
  mounted() {
  },
  updated() {
  },
  unmounted() {
  }
}, fa = {
  mounted() {
  },
  updated() {
  },
  unmounted() {
  }
}, Da = {
  mounted() {
  },
  updated() {
  },
  unmounted() {
  }
};
function Pl() {
  return {
    activeScope: d(null),
    isController: d(!1)
  };
}
function un() {
  return {
    getScopeForElement: () => null,
    isActiveScope: () => !1,
    deactivateScope: () => {
    },
    activateScope: () => {
    }
  };
}
function dt() {
  return window.bridge;
}
const Al = [
  { label: "Confirm", value: !0 },
  { label: "Cancel", value: !1 }
];
function rn(u, j, m = Al) {
  return new Promise((T) => {
    const B = document.createElement("div");
    B.className = "hotw-confirm-overlay";
    const w = document.createElement("div");
    w.className = "hotw-confirm-box";
    const y = document.createElement("h3");
    y.textContent = u || "Confirm";
    const c = document.createElement("p");
    c.textContent = j || "";
    const f = document.createElement("div");
    f.className = "hotw-confirm-actions";
    for (const H of m) {
      const p = document.createElement("button");
      p.type = "button", p.className = H.value ? "hotw-bng-btn hotw-bng-btn--main" : "hotw-bng-btn hotw-bng-btn--secondary", p.textContent = H.label, p.onclick = () => {
        B.remove(), T(H.value);
      }, f.appendChild(p);
    }
    w.appendChild(y), w.appendChild(c), w.appendChild(f), B.appendChild(w), document.body.appendChild(B);
  });
}
const de = {
  main: "main",
  secondary: "secondary",
  outlined: "outlined",
  text: "text",
  attention: "attention"
}, Tt = window.bngVue?.icons || {}, ce = qa({
  name: "BngButton",
  props: {
    accent: { type: String, default: "main" },
    disabled: Boolean
  },
  emits: ["click"],
  setup(u, { slots: j, emit: m, attrs: T }) {
    return () => Oe("button", {
      type: "button",
      ...T,
      class: ["bng-button", "hotw-bng-btn", `hotw-bng-btn--${u.accent}`, T.class],
      disabled: u.disabled,
      onClick: (B) => {
        u.disabled || m("click", B);
      }
    }, j.default ? j.default() : []);
  }
}), he = qa({
  name: "BngSwitch",
  props: {
    modelValue: Boolean,
    disabled: Boolean
  },
  emits: ["update:modelValue"],
  setup(u, { emit: j, attrs: m }) {
    return () => Oe("button", {
      type: "button",
      role: "switch",
      "aria-checked": String(!!u.modelValue),
      ...m,
      class: ["hotw-bng-switch", { "is-on": u.modelValue, "is-disabled": u.disabled }, m.class],
      disabled: u.disabled,
      onClick: () => {
        u.disabled || j("update:modelValue", !u.modelValue);
      }
    }, [Oe("span", { class: "hotw-bng-switch-thumb" })]);
  }
}), dn = qa({
  name: "BngSlider",
  props: {
    modelValue: { type: [Number, String], default: 0 },
    min: { type: [Number, String], default: 0 },
    max: { type: [Number, String], default: 100 },
    step: { type: [Number, String], default: 1 },
    disabled: Boolean
  },
  emits: ["update:modelValue"],
  setup(u, { emit: j, attrs: m }) {
    return () => Oe("input", {
      type: "range",
      ...m,
      class: ["hotw-bng-slider", m.class],
      min: u.min,
      max: u.max,
      step: u.step,
      value: u.modelValue,
      disabled: u.disabled,
      onInput: (T) => j("update:modelValue", Number(T.target.value))
    });
  }
}), cn = qa({
  name: "BngSelect",
  props: {
    modelValue: [String, Number, Boolean, Object],
    options: { type: Array, default: () => [] },
    config: { type: Object, default: () => ({}) },
    disabled: Boolean
  },
  emits: ["update:modelValue"],
  setup(u, { slots: j, emit: m, attrs: T }) {
    const B = (f) => {
      var H;
      return (H = u.config) != null && H.value ? u.config.value(f) : (f == null ? void 0 : f.value) ?? f;
    }, w = (f) => {
      var H;
      return (H = u.config) != null && H.label ? u.config.label(f) : (f == null ? void 0 : f.label) ?? String(f ?? "");
    }, y = K(() => Math.max(0, u.options.findIndex((f) => B(f) === u.modelValue))), c = (f) => {
      if (u.disabled || !u.options.length) return;
      const H = Math.max(0, Math.min(u.options.length - 1, y.value + f));
      H !== y.value && m("update:modelValue", B(u.options[H]));
    };
    return () => {
      const f = u.disabled || y.value <= 0, H = u.disabled || y.value >= u.options.length - 1, p = u.options[y.value];
      return Oe("div", { ...T, class: ["hotw-bng-select", { "is-disabled": u.disabled }, T.class] }, [
        j.previousButton ? j.previousButton({ click: () => c(-1), disabled: f }) : Oe("button", { type: "button", class: "hotw-bng-select-btn", disabled: f, onClick: () => c(-1) }, "‹"),
        Oe("span", { class: "hotw-bng-select-label" }, p !== void 0 ? w(p) : ""),
        j.nextButton ? j.nextButton({ click: () => c(1), disabled: H }) : Oe("button", { type: "button", class: "hotw-bng-select-btn", disabled: H, onClick: () => c(1) }, "›")
      ]);
    };
  }
}), Hl = qa({
  name: "BngIcon",
  props: { type: Object, color: String },
  setup(u, { attrs: j }) {
    return () => Oe("span", {
      ...j,
      class: ["hotw-bng-icon", j.class],
      style: { color: `var(--bng-icon-color, ${u.color || "currentColor"})` }
    }, u.type?.glyph || "");
  }
}), Bl = qa({
  name: "BngBinding",
  props: { uiEvent: String, controller: Boolean },
  setup(u) {
    return () => Oe("span", { class: "hotw-bng-binding" }, u.uiEvent === "subtab_l" ? "LB" : u.uiEvent === "subtab_r" ? "RB" : u.uiEvent || "");
  }
}), Rl = (u, j) => {
  const m = u.__vccOpts || u;
  for (const [T, B] of j)
    m[T] = B;
  return m;
}, vn = {
  key: 1,
  class: "hotw-icon",
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  "stroke-width": "1.7",
  "stroke-linecap": "round",
  "stroke-linejoin": "round",
  "aria-hidden": "true",
  focusable: "false"
}, hn = {
  key: 0,
  d: "M16 10.5v2a4 4 0 0 1-8 0v-2a4 4 0 0 1 8 0M13 13l4 4",
  stroke: "#20242c",
  "stroke-width": "2"
}, fn = {
  key: 1,
  d: "M16 7H9v10h7M9 12h6",
  stroke: "#20242c",
  "stroke-width": "2"
}, bn = ["d"], mn = {
  __name: "HotwIcon",
  props: { name: { type: String, default: "move" } },
  setup(u) {
    const j = { passengers: Tt.peopleOutline, "car-top": Tt.carTop }, m = {
      seat: ["M9 3h6a1 1 0 0 1 1 1v3H8V4a1 1 0 0 1 1-1z", "M8 7l-2 3v6h12v-6l-2-3M6 16l-1 4a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1l-1-4", "M9 10v3m6-3v3"],
      general: ["M10 2h4v3l3 1.7 2.6-1.5 2 3.5-2.6 1.5v3.6l2.6 1.5-2 3.5-2.6-1.5-3 1.7v3h-4v-3l-3-1.7-2.6 1.5-2-3.5L5 13.8v-3.6L2.4 8.7l2-3.5L7 6.7 10 5z", "M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0"],
      body: ["M9 4a3 3 0 1 0 6 0 3 3 0 0 0-6 0", "M7 8l-3 7 2 1 3-4v8h3v-6h0v6h3v-8l3 4 2-1-3-7-3 1h-4z"],
      hand: ["M7 13V7a1.5 1.5 0 0 1 3 0v5-8a1.5 1.5 0 0 1 3 0v8-6a1.5 1.5 0 0 1 3 0v7-3a1.5 1.5 0 0 1 3 0v6c0 4-2 6-6 6h-2c-2 0-3-1-4-3l-3-5a1.5 1.5 0 0 1 2-2z"],
      feet: ["M5 3c-2 2-2 5-1 7l2 3v5c0 3 5 3 5 0l-1-6-2-3V5c0-2-2-3-3-2z", "M17 3c2 2 2 5 1 7l-2 3v5c0 3-5 3-5 0l1-6 2-3V5c0-2 2-3 3-2z"],
      character: ["M8 7a4 4 0 1 0 8 0 4 4 0 0 0-8 0", "M4 21v-2c0-4 3-6 8-6s8 2 8 6v2", "M9 14l3 3 3-3"],
      head: ["M6 12V9a6 6 0 0 1 12 0v4l-2 2v5H9v-4l-3-2z", "M7 9h11M9 10v3h7v-3"],
      "head-straight": ["M7 21v-5l-3-3V9a6 6 0 0 1 12 0v3l-2 2v7", "M13 10h9m-3-3 3 3-3 3"],
      camera: ["M3 7h4l2-3h6l2 3h4v13H3z", "M8 13a4 4 0 1 0 8 0 4 4 0 0 0-8 0"],
      "head-tilt": ["M6 21v-5l-3-3V9a5 5 0 0 1 10 0v4l-2 2v6", "M19 4v16m-3-13 3-3 3 3m-6 10 3 3 3-3"],
      settings: ["M4 6h16M4 12h16M4 18h16", "M8 3v6m8 0v6M10 15v6"],
      "expand-panel": ["M4 5v14M8 12h12m-5-5 5 5-5 5"],
      "collapse-panel": ["M4 5v14M20 12H8m5-5-5 5 5 5"],
      animation: ["M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0", "M10 8l6 4-6 4z"],
      posture: ["M8 3a2 2 0 1 0 4 0 2 2 0 0 0-4 0", "M10 5v7l6 2 3 7M10 8l5 2 3-4M5 10v6h9"],
      "leg-posture": ["M5 3v6a3 3 0 0 0 3 3h6l3 8h4", "M2 5v9a3 3 0 0 0 3 3h7M5 17v4"],
      "leg-extension": ["M3 5l6 4 4 9h5", "M13 5l8 10m-4-1 4 1v-4M17 6l-4-1v4"],
      configurations: ["M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3z", "M14 18l3 3 5-7"],
      layers: ["M2 8l10-5 10 5-10 5z", "M2 12l10 5 10-5M2 16l10 5 10-5"],
      palette: ["M12 3a9 9 0 1 0 0 18h1a2 2 0 0 0 1-4 2 2 0 0 1 1-4h3a3 3 0 0 0 3-3c0-4-4-7-9-7z", "M7 8h.01M12 6h.01M17 8h.01M6 13h.01"],
      arm: ["M5 3l3 1 2 6 7 3 2 5-3 3-4-6-7-3-2-6z"],
      wheel: ["M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0", "M10 12a2 2 0 1 0 4 0 2 2 0 0 0-4 0", "M3 10l7 1m4 0 7-1m-10 4-1 7m3-7 1 7"],
      pedal: ["M8 3h8v11H8z", "M10 6h4m-4 3h4m-4 3h4M12 14v5l-4 2h10"],
      shifter: ["M9 5a3 3 0 1 0 6 0 3 3 0 0 0-6 0", "M12 8v8", "M8 16h8l3 5H5z"],
      edit: ["M4 16L16 4l4 4L8 20H4z", "M13 7l4 4M4 20l4-1"],
      move: ["M12 3v18M3 12h18", "M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3m12-6 3 3-3 3"],
      rotate: ["M19 8a8 8 0 1 0 1 7", "M19 3v5h-5"],
      fine: ["M4 6h16M4 12h16M4 18h16", "M8 3v6m8 0v6M10 15v6"],
      "elbow-width": ["M4 7l5 7 3-2 3 2 5-7", "M3 18h18m-15-3-3 3 3 3m12-6 3 3-3 3"],
      "elbow-bend": ["M5 4l3 10 10 5", "M10 8c5 0 8 3 8 7M15 12l3 3 3-3"],
      handbrake: ["M3 19h18", "M7 18l8-11 4 3-8 8", "M15 7l2-3 4 3-2 3"],
      horn: ["M3 10h5l7-5v14l-7-5H3z", "M18 8c2 2 2 6 0 8M21 5c4 4 4 10 0 14"],
      eye: ["M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z", "M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0"],
      skeleton: ["M10 4a2 2 0 1 0 4 0 2 2 0 0 0-4 0", "M12 6v9m-6-4 6-2 6 2m-6 4-4 6m4-6 4 6M4 13l2-2-1-4m15 6-2-2 1-4"],
      target: ["M4 12a8 8 0 1 0 16 0 8 8 0 0 0-16 0", "M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0", "M12 1v4m0 14v4M1 12h4m14 0h4"],
      debug: ["M8 8h8v9a4 4 0 0 1-8 0z", "M9 8V6a3 3 0 0 1 6 0v2M4 10l4 2m8 0 4-2M3 16h5m8 0h5M5 22l4-3m6 0 4 3M12 9v11"],
      code: ["M8 6l-6 6 6 6m8-12 6 6-6 6m-3-14-2 16"],
      reset: ["M4 8a9 9 0 1 1-1 8", "M4 3v5h5"],
      close: ["M6 6l12 12M18 6 6 18"],
      passengers: ["M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6m0 1a6 6 0 0 1 6 6v2"],
      "car-top": ["M7 2h10l2 4v12l-2 4H7l-2-4V6zM5 8l3 2h8l3-2M5 16l3-2h8l3 2M8 10v4m8-4v4"],
      check: ["M4 12l5 5L20 6"],
      download: ["M12 3v12m-4-4 4 4 4-4M4 16v4h16v-4"],
      trash: ["M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"],
      "chevron-left": ["M15 5l-7 7 7 7"],
      "chevron-right": ["M9 5l7 7-7 7"]
    };
    return (T, B) => j[u.name] ? (b(), _e(e(Hl), {
      key: 0,
      class: "hotw-icon",
      type: j[u.name],
      color: "currentColor",
      "aria-hidden": "true"
    }, null, 8, ["type"])) : (b(), _("svg", vn, [
      u.name === "key-q" || u.name === "key-e" ? (b(), _(ta, { key: 0 }, [
        B[0] || (B[0] = n("rect", {
          x: "2",
          y: "2",
          width: "20",
          height: "20",
          rx: "4",
          fill: "#f2f2f2",
          stroke: "none"
        }, null, -1)),
        u.name === "key-q" ? (b(), _("path", hn)) : (b(), _("path", fn))
      ], 64)) : (b(!0), _(ta, { key: 1 }, Sa(m[u.name] || m.move, (w, y) => (b(), _("path", {
        key: y,
        d: w
      }, null, 8, bn))), 128))
    ]));
  }
}, I = /* @__PURE__ */ Rl(mn, [["__scopeId", "data-v-b5787a40"]]);
const xa = {
  __name: "HotwSlider",
  props: { modelValue: [Number, String], value: [Number, String], min: [Number, String], max: { type: [Number, String], required: !0 }, step: [Number, String], disabled: Boolean, vertical: Boolean },
  emits: ["update:modelValue", "input", "change"],
  setup(u, { emit: j }) {
    const m = u, T = j, B = d(null);
    function w(c) {
      T("update:modelValue", c), T("input", { target: { value: c } }), T("change", c);
    }
    function y(c) {
      var C;
      const f = c.detail.name, H = (C = B.value) == null ? void 0 : C.$el, p = m.vertical ? ["focus_lr", "focus_l", "focus_r"] : ["focus_ud", "focus_u", "focus_d"];
      return !(H != null && H.contains(document.activeElement)) || !p.includes(f) ? !0 : (Math.abs(Number(c.detail.value) || 0) >= 0.5, H.closest(".hotw-panel"), !1);
    }
    return (c, f) => we((b(), _e(e(dn), {
      ref_key: "slider",
      ref: B,
      class: "hotw-native-slider",
      "model-value": Number(u.modelValue ?? u.value ?? 0),
      min: u.min,
      max: u.max,
      step: u.step,
      disabled: u.disabled,
      "ui-nav-focus": { direction: u.vertical ? "vertical" : "horizontal" },
      debounce: 0,
      "onUpdate:modelValue": w
    }, null, 8, ["model-value", "min", "max", "step", "disabled", "ui-nav-focus"])), [
      [
        e(fa),
        y,
        "focus_lr,focus_ud,focus_l,focus_r,focus_u,focus_d",
        { focusRequired: !0 }
      ]
    ]);
  }
}, gn = { class: "hotw-axes" }, pn = { class: "hotw-axis" }, It = {
  __name: "HotwAxes",
  props: { vector: Array, axes: Array, directions: Array, extent: Number, step: Number, disabled: Boolean, format: Function, label: String, rotation: Boolean },
  emits: ["axis", "change"],
  setup(u, { emit: j }) {
    const m = j, T = d(null), B = d(120);
    let w;
    return pa(() => {
      w = new ResizeObserver(() => {
        var c;
        const y = (c = T.value) == null ? void 0 : c.clientHeight;
        y > 0 && (B.value = y);
      }), w.observe(T.value);
    }), ha(() => w == null ? void 0 : w.disconnect()), (y, c) => (b(), _("div", gn, [
      n("div", pn, [
        n("label", null, s(e(a)(u.rotation ? "Twist" : "Depth")), 1),
        n("div", {
          ref_key: "track",
          ref: T,
          class: "hotw-axis-track",
          style: wa({ "--hotw-track-length": B.value + "px" })
        }, [
          (b(), _e(xa, {
            key: u.rotation ? "twist" : "depth",
            vertical: "",
            value: u.vector[u.axes[2]] * u.directions[2],
            min: -u.extent,
            max: u.extent,
            step: u.step,
            disabled: u.disabled,
            "aria-label": u.label + " " + e(a)(u.rotation ? "Twist" : "Depth"),
            onInput: c[0] || (c[0] = (f) => m("axis", 2, Number(f.target.value))),
            onChange: c[1] || (c[1] = (f) => m("change"))
          }, null, 8, ["value", "min", "max", "step", "disabled", "aria-label"]))
        ], 4),
        n("output", null, s(e(a)(u.format(u.vector[u.axes[2]] * u.directions[2]))), 1)
      ])
    ]));
  }
}, wn = ["tabindex", "aria-disabled", "data-hotw-stick-active"], Ct = {
  __name: "HotwStickSurface",
  props: { disabled: Boolean },
  emits: ["move", "finish"],
  setup(u, { expose: j, emit: m }) {
    const T = u, B = m, w = d(null), y = d(!1), c = Aa("hotwController", d(!1)), f = "hotw-stick-" + tn().uid;
    let H = 0, p = 0, C = null, O = null;
    const ee = (S) => Number.isFinite(Number(S)) ? Math.max(-1, Math.min(1, Number(S))) : 0;
    function M() {
      C !== null && cancelAnimationFrame(C), C = null, O = null, H = 0, p = 0;
    }
    function F(S) {
      if (C = null, !y.value || T.disabled) {
        M();
        return;
      }
      const ne = O === null ? 1 / 60 : Math.min(0.05, (S - O) / 1e3);
      O = S;
      const ae = Math.hypot(H, p), qe = Math.max(0, (Math.min(1, ae) - 0.18) / 0.82);
      qe && B("move", H / ae * qe * ne * 0.8, p / ae * qe * ne * 0.8), ae > 0.18 ? C = requestAnimationFrame(F) : O = null;
    }
    function E() {
      C === null && Math.hypot(H, p) > 0.18 && (C = requestAnimationFrame(F));
    }
    function W() {
      var S;
      T.disabled || (y.value = !0, M(), (S = w.value) == null || S.focus({ preventScroll: !0 }));
    }
    function X() {
      const S = y.value;
      y.value = !1, M(), S && B("finish");
    }
    function q() {
      !T.disabled && y.value;
    }
    function D(S = !0) {
      var ne;
      y.value && (X(), S && !T.disabled && ((ne = w.value) == null || ne.focus({ preventScroll: !0 })));
    }
    function R() {
      return T.disabled ? !0 : (y.value ? D() : q(), !1);
    }
    function J() {
      return y.value ? (D(), !1) : !0;
    }
    function oe(S) {
      return ["focus_lr", "focus_ud"].includes(S.detail.name) ? z(S) : be(S);
    }
    function z(S) {
      return !y.value || T.disabled ? !0 : (S.detail.name === "focus_lr" ? H = ee(S.detail.value) : p = ee(S.detail.value), E(), !1);
    }
    function be(S) {
      if (!y.value || T.disabled) return !0;
      const ne = S.detail.value ? 1 : 0, ae = S.detail.name;
      return ae === "focus_l" || ae === "focus_r" ? H = ne * (ae === "focus_r" ? 1 : -1) : p = ne * (ae === "focus_u" ? 1 : -1), E(), !1;
    }
    function Ie() {
      c.value && q();
    }
    function Q(S) {
      S.key === "Enter" || S.key === " " ? (S.preventDefault(), R()) : S.key === "Escape" && y.value && (S.preventDefault(), S.stopPropagation(), D());
    }
    function re(S) {
      var ne;
      (ne = w.value) != null && ne.contains(S.relatedTarget) || D(!1);
    }
    return Je(() => T.disabled, (S) => {
      S && D(!1);
    }), Je(c, (S) => {
      S || D(!1);
    }), ha(M), j({ focus: (S) => {
      var ne;
      return (ne = w.value) == null ? void 0 : ne.focus(S);
    }, getBoundingClientRect: () => w.value.getBoundingClientRect(), setPointerCapture: (S) => w.value.setPointerCapture(S), releasePointerCapture: (S) => w.value.releasePointerCapture(S), hasPointerCapture: (S) => w.value.hasPointerCapture(S) }), (S, ne) => we((b(), _("div", {
      ref_key: "surface",
      ref: w,
      "bng-nav-item": "",
      role: "group",
      tabindex: u.disabled ? -1 : 0,
      "aria-disabled": u.disabled,
      class: fe({ "hotw-stick-active": y.value }),
      "data-hotw-stick-active": y.value,
      onActivate: W,
      onDeactivate: X,
      onSuspend: X,
      onClick: Ie,
      onKeydown: Q,
      onFocusout: re
    }, [
      rt(S.$slots, "default")
    ], 42, wn)), [
      [e(tl), { scopeId: f, handlesOwnFocus: !0, canActivate: () => !u.disabled, canBubbleEvent: () => !y.value }],
      [
        e(fa),
        R,
        "ok",
        { focusRequired: !0 }
      ],
      [
        e(fa),
        J,
        "back",
        { focusRequired: !0 }
      ],
      [
        e(fa),
        oe,
        "focus_lr,focus_ud,focus_l,focus_r,focus_u,focus_d",
        { focusRequired: !0 }
      ]
    ]);
  }
}, Ba = {
  __name: "HotwSelect",
  props: { modelValue: [String, Number, Boolean, Object], options: { type: Array, required: !0 }, config: Object, disabled: Boolean },
  emits: ["update:modelValue"],
  setup(u, { emit: j }) {
    const m = u, T = K(() => ({ ...m.config, label: (w) => {
      var y;
      return a((y = m.config) != null && y.label ? m.config.label(w) : (w == null ? void 0 : w.label) || "");
    } })), B = j;
    return (w, y) => (b(), _e(e(cn), {
      "model-value": u.modelValue,
      options: u.options,
      config: T.value,
      disabled: u.disabled,
      "onUpdate:modelValue": y[0] || (y[0] = (c) => B("update:modelValue", c))
    }, {
      previousButton: k((c) => [
        i(e(ce), {
          "bng-no-nav": "true",
          accent: e(de).text,
          disabled: u.disabled || c.disabled,
          "data-testid": "previous-btn",
          "aria-label": e(a)("Previous option"),
          onClick: c.click
        }, {
          default: k(() => [
            i(I, { name: "chevron-left" })
          ]),
          _: 1
        }, 8, ["accent", "disabled", "aria-label", "onClick"])
      ]),
      nextButton: k((c) => [
        i(e(ce), {
          "bng-no-nav": "true",
          accent: e(de).text,
          disabled: u.disabled || c.disabled,
          "data-testid": "next-btn",
          "aria-label": e(a)("Next option"),
          onClick: c.click
        }, {
          default: k(() => [
            i(I, { name: "chevron-right" })
          ]),
          _: 1
        }, 8, ["accent", "disabled", "aria-label", "onClick"])
      ]),
      _: 1
    }, 8, ["model-value", "options", "config", "disabled"]));
  }
}, yn = {
  key: 0,
  class: "hotw-options hotw-size"
}, kn = { class: "hotw-setting-copy" }, _n = { class: "hotw-bend-controls" }, Cn = { class: "hotw-range" }, ut = {
  __name: "ScaleControl",
  props: { scope: String, active: Boolean, disabled: Boolean },
  emits: ["busy"],
  setup(u, { emit: j }) {
    const m = u, T = j, { events: B } = dt(), w = d({ available: !1 }), y = d(100), c = d(100), f = d(!1), H = K(() => ({ body: "Body size", hands: "Hand size", feet: "Foot size" })[m.scope]), p = K(() => ({ body: "body", hands: "hand", feet: "feet" })[m.scope]), C = K(() => ({ body: "Make the character smaller or larger.", hands: "Make both hands smaller or larger.", feet: "Make both feet smaller or larger." })[m.scope]), O = K(() => y.value !== c.value);
    let ee = !1, M;
    const F = Aa("hotwMenuRequest")();
    function E(R) {
      if (!R || R.success === !1) throw Error((R == null ? void 0 : R.message) || "Could not update size.");
      const J = R.key !== w.value.key, oe = O.value;
      w.value = { ...R, available: R.available && (m.scope !== "hands" || R.handsAvailable) }, R.values && (c.value = Math.round(R.values[m.scope] * 100), (J || !oe) && (y.value = c.value));
    }
    function W(R, J = "info") {
      ee || B.emit("toastrMsg", { label: "hotw-size-status", type: J, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[J] || "Status"), msg: a(R), config: { timeOut: J === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function X(R) {
      W(R.message || String(R), "error");
    }
    async function q() {
      if (!(ee || !m.active || f.value))
        try {
          const R = await F("getSizeSettings");
          ee || E(R);
        } catch (R) {
          X(R);
        }
    }
    async function D() {
      if (!(ee || f.value || m.disabled || !O.value)) {
        f.value = !0, T("busy", !0);
        try {
          const R = await F("applySizeSettings", m.scope, y.value / 100, w.value.key);
          ee || (E(R), y.value = c.value, W(H.value + " applied.", "success"));
        } catch (R) {
          X(R);
        } finally {
          ee || (f.value = !1, T("busy", !1));
        }
      }
    }
    return Je(() => m.active, (R) => {
      R ? q() : y.value = c.value;
    }), pa(() => {
      q(), M = setInterval(q, 1e3);
    }), ha(() => {
      ee = !0, clearInterval(M), T("busy", !1);
    }), (R, J) => w.value.available ? (b(), _("div", yn, [
      n("div", {
        class: fe(["hotw-setting hotw-range-row", { "hotw-disabled": u.disabled }]),
        "bng-nav-priority-container": ""
      }, [
        n("div", kn, [
          n("strong", null, [
            i(I, { name: p.value }, null, 8, ["name"]),
            U(s(e(a)(H.value)), 1)
          ]),
          n("span", null, s(e(a)(C.value)), 1)
        ]),
        n("div", _n, [
          n("div", Cn, [
            i(xa, {
              modelValue: y.value,
              "onUpdate:modelValue": J[0] || (J[0] = (oe) => y.value = oe),
              modelModifiers: { number: !0 },
              min: "50",
              max: "150",
              step: "1",
              disabled: u.disabled || f.value,
              "aria-label": H.value
            }, null, 8, ["modelValue", "disabled", "aria-label"]),
            n("output", null, s(e(a)(y.value)) + "%", 1)
          ]),
          i(e(ce), {
            accent: e(de).secondary,
            disabled: u.disabled || f.value || !O.value,
            onClick: D
          }, {
            default: k(() => [
              U(s(e(a)("Apply")), 1)
            ]),
            _: 1
          }, 8, ["accent", "disabled"])
        ])
      ], 2)
    ])) : le("", !0);
  }
}, Mn = { class: "target-picker" }, Sn = {
  __name: "TargetPicker",
  props: { kind: String, side: String, editor: [Number, String], disabled: Boolean },
  emits: ["busy", "opened", "error"],
  setup(u, { emit: j }) {
    const m = u, T = j, B = Aa("hotwMenuRequest")(), w = d(null), y = d(!1), c = d([]), f = d(""), H = { label: (E) => (E == null ? void 0 : E.label) || "", value: (E) => E.value };
    let p = 0, C = !1;
    Je(y, (E) => T("busy", E), { flush: "sync" });
    function O(E) {
      var W;
      if (!(E != null && E.success)) throw Error(((W = E == null ? void 0 : E.message) == null ? void 0 : W.replace(/^.*\.lua[^:]*:\d+:\s*/, "")) || "Please try again.");
      return E;
    }
    async function ee() {
      if (m.disabled || y.value) return;
      const E = p;
      y.value = !0;
      try {
        const W = m.side ? [m.kind, m.editor, m.side] : [m.kind, m.editor], X = O(await B("openTargetPicker", ...W));
        if (E !== p) {
          await B("closeTargetPicker", X.session);
          return;
        }
        c.value = X.options, f.value = X.selected, w.value = X.session, T("opened");
      } catch (W) {
        !C && E === p && T("error", W);
      } finally {
        y.value = !1;
      }
    }
    async function M(E) {
      if (!w.value || y.value || E === f.value) return;
      const W = p;
      y.value = !0;
      try {
        O(await B("previewTargetPicker", w.value, E)), W === p && (f.value = E, c.value = c.value.filter((X) => X.value !== "saved"));
      } catch (X) {
        !C && W === p && T("error", X);
      } finally {
        y.value = !1;
      }
    }
    function F() {
      p++;
      const E = w.value;
      w.value = null, E && B("closeTargetPicker", E).catch(() => {
      });
    }
    return Je(() => [m.kind, m.side, m.editor], F, { flush: "sync" }), ha(() => {
      C = !0, F(), y.value = !1;
    }), (E, W) => (b(), _("section", Mn, [
      i(e(ce), {
        class: "target-picker-toggle",
        accent: e(de).outlined,
        disabled: u.disabled || y.value,
        "aria-expanded": !!w.value,
        onClick: W[0] || (W[0] = (X) => w.value ? F() : ee())
      }, {
        default: k(() => [
          i(I, { name: "target" }),
          U(s(e(a)("Change target")), 1)
        ]),
        _: 1
      }, 8, ["accent", "disabled", "aria-expanded"]),
      w.value ? (b(), _e(Ba, {
        key: 0,
        "model-value": f.value,
        options: c.value,
        config: H,
        disabled: u.disabled || y.value,
        "aria-label": e(a)("Vehicle point"),
        "onUpdate:modelValue": M
      }, null, 8, ["model-value", "options", "disabled", "aria-label"])) : le("", !0)
    ]));
  }
}, Tl = /* @__PURE__ */ Rl(Sn, [["__scopeId", "data-v-9bcede97"]]), xn = ["aria-busy"], Vn = { class: "hotw-editor-primary" }, $n = {
  key: 0,
  class: "hotw-empty"
}, Bn = ["data-hotw-icon"], En = { class: "hotw-setting hotw-placement-card" }, Pn = { class: "hotw-edit-toggle" }, An = {
  class: "hotw-setting hotw-setting-switch",
  "bng-nav-priority-container": ""
}, Hn = { class: "hotw-setting-copy" }, Rn = ["inert"], Tn = { class: "hotw-grid-wrap" }, In = { class: "hotw-readout" }, Ln = { class: "hotw-editor-options" }, Fn = {
  class: "hotw-section-title",
  "data-hotw-section": "setup",
  tabindex: "-1",
  "data-hotw-icon": "settings"
}, Nn = ["disabled"], Un = {
  class: "hotw-setting",
  "bng-nav-priority-container": ""
}, On = { class: "hotw-setting-copy" }, Dn = {
  class: "hotw-setting",
  "bng-nav-priority-container": ""
}, qn = { class: "hotw-setting-copy" }, zn = {
  class: "hotw-setting",
  "bng-nav-priority-container": ""
}, jn = { class: "hotw-setting-copy" }, Wn = {
  class: "hotw-setting hotw-setting-switch",
  "bng-nav-priority-container": ""
}, Kn = { class: "hotw-setting-copy" }, Gn = { class: "hotw-actions" }, Jn = { class: "hotw-footer" }, Yn = {
  __name: "FeetCalibration",
  props: { active: Boolean, footerTarget: Object, confirmReset: Function },
  emits: ["busy", "selection", "editing"],
  setup(u, { emit: j }) {
    const m = j, T = u, { events: B } = dt(), w = d({ available: !1 }), y = d({}), c = d(null), f = d(!1), H = d("L"), p = d("throttle"), C = d("position"), O = d(!1), ee = d(null), M = K({ get: () => H.value === "L" ? "clutch" : p.value, set: (r) => {
      r === "clutch" ? H.value = "L" : (H.value = "R", p.value = r);
    } }), F = [{ label: "Left foot", value: "L" }, { label: "Right foot", value: "R" }], E = { clutch: "Clutch", throttle: "Accelerator", brake: "Brake" }, W = K(() => (H.value === "L" ? ["clutch"] : ["throttle", "brake"]).map((r) => {
      var g;
      return ((g = w.value.pedals) == null ? void 0 : g.find((L) => L.value === r)) || { value: r, label: E[r] };
    })), X = K(() => !!(c.value && y.value[M.value])), q = d(!1), D = d(!1), R = d(!1), J = d(!1), oe = d(!1), z = K(() => q.value || R.value || J.value || oe.value), be = { label: (r) => (r == null ? void 0 : r.label) || "", value: (r) => r == null ? void 0 : r.value }, Ie = [{ label: "Move", value: "position" }, { label: "Rotate", value: "rotation" }], Q = [1, 0, 0, 0, 1, 0, 0, 0, 1], re = K(() => {
      var r, g;
      return ((g = (r = w.value.pedals) == null ? void 0 : r.find((L) => L.value === M.value)) == null ? void 0 : g.editorBasis) || Q;
    });
    function S(r) {
      return [r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]];
    }
    function ne(r, g) {
      return Array.from({ length: 9 }, (L, Le) => {
        const ye = Math.floor(Le / 3) * 3, ke = Le % 3;
        return r[ye] * g[ke] + r[ye + 1] * g[ke + 3] + r[ye + 2] * g[ke + 6];
      });
    }
    function ae(r, g) {
      return [0, 3, 6].map((L) => r[L] * g[0] + r[L + 1] * g[1] + r[L + 2] * g[2]);
    }
    function qe(r) {
      const [g, L, Le] = r.map((aa) => aa * Math.PI / 180), ye = Math.sin(g), ke = Math.cos(g), ga = Math.sin(L), ba = Math.cos(L), Ia = Math.sin(Le), Va = Math.cos(Le);
      return [Va * ba, Va * ga * ye - Ia * ke, Va * ga * ke + Ia * ye, Ia * ba, Ia * ga * ye + Va * ke, Ia * ga * ke - Va * ye, -ga, ba * ye, ba * ke];
    }
    function Be(r) {
      const g = Math.max(-1, Math.min(1, -r[6])), L = 1 - Math.abs(g) < 1e-12 ? Math.sign(g) * Math.PI / 2 : Math.asin(g), Le = Math.abs(Math.cos(L)) > 1e-7;
      return [Le ? Math.atan2(r[7], r[8]) : 0, L, Le ? Math.atan2(r[3], r[0]) : Math.atan2(-r[1], r[4])].map((ye) => ye * 180 / Math.PI);
    }
    function Ye(r, g, L) {
      return g === "position" ? ae(L, r) : Be(ne(ne(L, qe(r)), S(L)));
    }
    const me = K(() => {
      var r;
      return Ye(((r = y.value[M.value]) == null ? void 0 : r[C.value]) || [0, 0, 0], C.value, re.value);
    }), He = K(() => C.value === "position" ? [0, 2, 1] : [2, 0, 1]), Ce = K(() => C.value === "position" ? [-1, 1, -1] : [1, 1, -1]), Ee = K(() => C.value === "position" ? 0.5 : 180), Ze = K(() => (C.value === "position" ? 5e-3 : 2) * (O.value ? 0.2 : 1)), Fe = K(() => ({ left: 50 + me.value[He.value[0]] / Ee.value * 46 * Ce.value[0] + "%", top: 50 - me.value[He.value[1]] / Ee.value * 46 * Ce.value[1] + "%" })), Me = (r) => JSON.parse(JSON.stringify(r)), ze = (r, g) => Math.max(-g, Math.min(g, r)), Se = (r) => (r >= 0 ? "+" : "") + (r * (C.value === "position" ? 100 : 1)).toFixed(C.value === "position" ? 1 : 0) + (C.value === "position" ? " cm" : "°");
    let se = !1, De = null, xe = null, je = null, Re = null, Xe = 0, Ne = null, ia = null;
    const We = Aa("hotwMenuRequest")();
    function ea(r) {
      if (!r || r.success === !1) throw Error((r == null ? void 0 : r.message) || "Please try again.");
      return r;
    }
    function Ke(r, g = "info") {
      se || B.emit("toastrMsg", { label: "hotw-feet-status", type: g, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[g] || "Status"), msg: a(r), config: { timeOut: g === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function sa(r) {
      Ke(r.message || String(r), "error");
    }
    function x(r) {
      ea(r), !se && (f.value = !0, w.value = r, r.values && (y.value = Me(r.values)));
    }
    function N(r, g = M.value, L = C.value, Le = re.value) {
      y.value[g] && (y.value[g][L] = Ye(r, L, S(Le)).map((ye) => ze(ye, L === "position" ? 0.5 : 180)), la());
    }
    Je(z, (r) => m("busy", r)), Je(c, (r) => m("editing", !!r));
    async function h() {
      if (!(se || z.value)) {
        q.value = !0;
        try {
          const r = ea(await We("openFootEditor"));
          if (se) {
            r.session && await We("closeFootEditor", r.session, !1);
            return;
          }
          if (!r.session) throw Error(r.message || "Could not start foot editing.");
          x(r), c.value = r.session, ia = null, M.value !== r.selected && la(), Ke("Foot editing is ready.");
        } catch (r) {
          sa(r);
        } finally {
          se || (q.value = !1);
        }
      }
    }
    function Z(r) {
      r ? h() : Ke("Save or cancel your changes before leaving editing mode.", "warning");
    }
    function V() {
      xe === null && !se && (xe = requestAnimationFrame(() => {
        xe = null, P();
      }));
    }
    function la() {
      !c.value || se || (je = { id: c.value, values: Me(y.value), pedal: M.value, revision: ++Xe }, V());
    }
    function P() {
      if (se || Re || !je) return;
      const r = je;
      je = null, D.value = !0;
      const g = We("previewFootEditor", r.id, r.values, r.pedal).then(ea).then((L) => {
        ia = null, !se && c.value === r.id && Xe === r.revision && x(L);
      }).catch((L) => {
        ia = L, sa(L);
      }).finally(() => {
        Re === g && (Re = null), se || (D.value = !1, je && V());
      });
      Re = g;
    }
    async function Y() {
      for (xe !== null && (cancelAnimationFrame(xe), xe = null), P(); Re; )
        await Re, je && P();
      if (ia) throw ia;
    }
    function Ge() {
      Y().catch(() => {
      });
    }
    function v() {
      je = null, xe !== null && (cancelAnimationFrame(xe), xe = null);
    }
    async function A(r) {
      if (se || z.value || !c.value) return;
      q.value = !0;
      const g = c.value;
      try {
        if (r ? await Y() : (v(), Re && await Re), se) return;
        const L = ea(await We("closeFootEditor", g, r));
        c.value = null, x(L), Ke(r ? "Foot configuration saved." : "Changes discarded.", r ? "success" : "info");
      } catch (L) {
        sa(L);
      } finally {
        se || (q.value = !1);
      }
    }
    async function ue() {
      if (se || z.value || !c.value) return;
      const r = c.value, g = M.value;
      if (!(!T.confirmReset || !await T.confirmReset("this foot") || se || c.value !== r || M.value !== g)) {
        q.value = !0, v();
        try {
          if (Re && await Re, se) return;
          x(await We("resetFootEditor", c.value, M.value)), ia = null, Ke("Default foot placement restored. Save to keep this change.");
        } catch (L) {
          sa(L);
        } finally {
          se || (q.value = !1);
        }
      }
    }
    Je(M, (r) => {
      m("selection", r), c.value && !q.value && la();
    }, { immediate: !0 }), Je(() => T.active, async (r) => {
      if (r || !c.value) return;
      q.value = !0, v();
      const g = c.value;
      try {
        Re && await Re, se || (x(await We("closeFootEditor", g, !1)), c.value = null);
      } catch (L) {
        sa(L);
      } finally {
        se || (q.value = !1);
      }
    });
    function Pe(r) {
      se || q.value || J.value || !c.value || r.button !== 0 || (r.preventDefault(), ee.value.focus(), ee.value.setPointerCapture(r.pointerId), Ne = { id: r.pointerId, rect: ee.value.getBoundingClientRect(), base: [...me.value], frame: [...re.value], x: r.clientX, y: r.clientY, axes: [...He.value], directions: [...Ce.value], pedal: M.value, mode: C.value, extent: Ee.value, fine: O.value }, R.value = !0, Ae(r));
    }
    function Ae(r) {
      const g = Ne;
      if (!g || g.id !== r.pointerId) return;
      const L = [...g.base], Le = g.rect.width * 0.46, ye = g.rect.height * 0.46;
      L[g.axes[0]] = ze(g.fine ? g.base[g.axes[0]] + (r.clientX - g.x) / Le * g.extent * 0.2 * g.directions[0] : (r.clientX - g.rect.left - g.rect.width / 2) / Le * g.extent * g.directions[0], g.extent), L[g.axes[1]] = ze(g.fine ? g.base[g.axes[1]] - (r.clientY - g.y) / ye * g.extent * 0.2 * g.directions[1] : -(r.clientY - g.rect.top - g.rect.height / 2) / ye * g.extent * g.directions[1], g.extent), N(L, g.pedal, g.mode, g.frame);
    }
    function Ha(r) {
      !Ne || r && r.pointerId !== Ne.id || (Ne = null, R.value = !1, Ge());
    }
    function Ra(r, g) {
      if (se || z.value || !c.value) return;
      const L = [...me.value], Le = Ee.value * (O.value ? 0.2 : 1);
      for (const [ye, ke] of [[0, r], [1, g]]) L[He.value[ye]] = ze(L[He.value[ye]] + ke * Le * Ce.value[ye], Ee.value);
      N(L);
    }
    function Ta(r, g) {
      if (se || z.value || !c.value) return;
      const L = [...me.value];
      L[He.value[r]] = ze(g * Ce.value[r], Ee.value), N(L);
    }
    function Mt(r) {
      const g = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [1, 1], ArrowDown: [1, -1] };
      if (!g[r.key] || q.value || J.value || !c.value) return;
      r.preventDefault(), r.stopPropagation();
      const [L, Le] = g[r.key], ye = [...me.value];
      ye[He.value[L]] = ze(ye[He.value[L]] + Le * Ze.value * Ce.value[L], Ee.value), N(ye);
    }
    async function ya() {
      if (!(se || q.value || D.value || je || Ne))
        try {
          const r = ea(await We("getPedalSettings"));
          if (se) return;
          if (r.key !== w.value.key || r.available !== w.value.available) {
            const g = c.value;
            c.value = null, v(), x(r), g && await We("closeFootEditor", g, !1);
          } else c.value ? w.value = { ...w.value, pedals: r.pedals } : x(r);
        } catch (r) {
          sa(r);
        }
    }
    return pa(() => {
      ya(), De = setInterval(ya, 1e3);
    }), ha(() => {
      se = !0, clearInterval(De), v(), Ne = null, m("busy", !1), B.emit("toastrClose", "hotw-feet-status");
      const r = c.value;
      r && Promise.resolve(Re).catch(() => {
      }).then(() => We("closeFootEditor", r, !1)).catch(() => {
      });
    }), (r, g) => (b(), _("div", {
      class: "hotw-body hotw-feet hotw-editor-layout",
      "aria-busy": q.value || D.value
    }, [
      n("div", Vn, [
        f.value && !w.value.available ? (b(), _("p", $n, s(e(a)(w.value.message || "Enter a vehicle to adjust your feet.")), 1)) : (b(), _(ta, { key: 1 }, [
          n("h3", {
            class: "hotw-section-title",
            "data-hotw-section": "position",
            tabindex: "-1",
            "data-hotw-icon": C.value === "position" ? "move" : "rotate"
          }, [
            i(I, {
              name: C.value === "position" ? "move" : "rotate"
            }, null, 8, ["name"]),
            n("span", null, s(e(a)(C.value === "position" ? "Position" : "Rotation")), 1)
          ], 8, Bn),
          n("div", En, [
            n("div", Pn, [
              n("div", An, [
                n("div", Hn, [
                  n("strong", null, [
                    i(I, { name: "edit" }),
                    U(s(e(a)("Editing mode")), 1)
                  ]),
                  n("span", null, s(e(a)("Turn on to adjust the foot position.")), 1)
                ]),
                i(e(he), {
                  "model-value": !!c.value,
                  disabled: z.value || !w.value.available,
                  "aria-label": e(a)("Enable foot editing"),
                  "onUpdate:modelValue": Z
                }, null, 8, ["model-value", "disabled", "aria-label"])
              ])
            ]),
            n("div", {
              class: fe(["hotw-setting-copy", { "hotw-disabled": !X.value || z.value }])
            }, [
              n("strong", null, s(e(a)("Adjustment")), 1),
              n("span", null, s(e(a)("Drag the grid in any direction. Use the slider for {axis}.", { axis: e(a)((C.value === "position" ? "depth" : "twist") == "depth" ? "Depth" : "Twist") })), 1)
            ], 2),
            n("div", {
              class: fe(["hotw-editor", { "hotw-disabled": !X.value || z.value }]),
              inert: !X.value
            }, [
              n("div", Tn, [
                i(Ct, {
                  ref_key: "grid",
                  ref: ee,
                  class: "hotw-grid",
                  disabled: !c.value || z.value,
                  onMove: Ra,
                  onFinish: Ge,
                  tabindex: !c.value || q.value || J.value ? -1 : 0,
                  "aria-disabled": !c.value || q.value || J.value,
                  role: "group",
                  "aria-label": e(a)("Foot placement grid"),
                  onKeydown: Mt,
                  onPointerdown: Pe,
                  onPointermove: Ae,
                  onPointerup: Ha,
                  onPointercancel: Ha,
                  onLostpointercapture: Ha
                }, {
                  default: k(() => [
                    n("span", {
                      class: "hotw-point",
                      style: wa(Fe.value)
                    }, null, 4)
                  ]),
                  _: 1
                }, 8, ["disabled", "tabindex", "aria-disabled", "aria-label"]),
                n("div", In, [
                  n("span", null, [
                    U(s(e(a)("Horizontal")) + " ", 1),
                    n("b", null, s(e(a)(Se(me.value[He.value[0]] * Ce.value[0]))), 1)
                  ]),
                  n("span", null, [
                    U(s(e(a)("Vertical")) + " ", 1),
                    n("b", null, s(e(a)(Se(me.value[He.value[1]] * Ce.value[1]))), 1)
                  ])
                ])
              ]),
              i(It, {
                vector: me.value,
                axes: He.value,
                directions: Ce.value,
                extent: Ee.value,
                step: Ze.value,
                rotation: C.value === "rotation",
                disabled: !c.value || z.value,
                format: Se,
                label: e(a)("Foot"),
                onAxis: Ta,
                onChange: Ge
              }, null, 8, ["vector", "axes", "directions", "extent", "step", "rotation", "disabled", "label"])
            ], 10, Rn)
          ])
        ], 64))
      ]),
      we((b(), _("div", Ln, [
        !f.value || w.value.available ? (b(), _(ta, { key: 0 }, [
          n("h3", Fn, [
            i(I, { name: "settings" }),
            n("span", null, s(e(a)("Setup")), 1)
          ]),
          i(ut, {
            scope: "feet",
            active: u.active,
            disabled: q.value || R.value,
            onBusy: g[0] || (g[0] = (L) => J.value = L)
          }, null, 8, ["active", "disabled"]),
          n("fieldset", {
            class: fe(["hotw-options", { "hotw-disabled": !c.value || z.value }]),
            disabled: !c.value || z.value
          }, [
            n("div", Un, [
              n("div", On, [
                n("strong", null, [
                  i(I, { name: "feet" }),
                  U(s(e(a)("Editing foot")), 1)
                ]),
                n("span", null, s(e(a)("Select the foot you want to place.")), 1)
              ]),
              i(Ba, {
                modelValue: H.value,
                "onUpdate:modelValue": g[1] || (g[1] = (L) => H.value = L),
                options: F,
                config: be,
                disabled: !c.value || z.value,
                "aria-label": e(a)("Editing foot")
              }, null, 8, ["modelValue", "disabled", "aria-label"])
            ]),
            n("div", Dn, [
              n("div", qn, [
                n("strong", null, [
                  i(I, { name: "pedal" }),
                  U(s(e(a)("Editing target")), 1)
                ]),
                n("span", null, s(e(a)("Choose a pedal or the foot's resting position.")), 1)
              ]),
              i(Ba, {
                modelValue: M.value,
                "onUpdate:modelValue": g[2] || (g[2] = (L) => M.value = L),
                options: W.value,
                config: be,
                disabled: !c.value || z.value,
                "aria-label": e(a)("Editing pedal")
              }, null, 8, ["modelValue", "options", "disabled", "aria-label"])
            ]),
            n("div", zn, [
              n("div", jn, [
                n("strong", null, [
                  i(I, { name: "move" }),
                  U(s(e(a)("Edit mode")), 1)
                ]),
                n("span", null, s(e(a)("Move or rotate the selected foot.")), 1)
              ]),
              i(Ba, {
                modelValue: C.value,
                "onUpdate:modelValue": g[3] || (g[3] = (L) => C.value = L),
                options: Ie,
                config: be,
                disabled: !c.value || z.value,
                "aria-label": e(a)("Foot edit mode")
              }, null, 8, ["modelValue", "disabled", "aria-label"])
            ]),
            n("div", Wn, [
              n("div", Kn, [
                n("strong", null, [
                  i(I, { name: "fine" }),
                  U(s(e(a)("Fine adjustment")), 1)
                ]),
                n("span", null, s(e(a)("Use smaller movement steps.")), 1)
              ]),
              i(e(he), {
                modelValue: O.value,
                "onUpdate:modelValue": g[4] || (g[4] = (L) => O.value = L),
                disabled: !c.value || z.value,
                "aria-label": e(a)("Fine foot adjustment")
              }, null, 8, ["modelValue", "disabled", "aria-label"])
            ])
          ], 10, Nn)
        ], 64)) : le("", !0),
        rt(r.$slots, "tail")
      ])), [
        [
          e(Da),
          !!r.$slots.tail,
          void 0,
          { force: !0 }
        ]
      ]),
      c.value ? (b(), _e(on, {
        key: 0,
        to: u.footerTarget,
        disabled: !u.footerTarget
      }, [
        we(n("div", Gn, [
          u.active ? (b(), _e(Tl, {
            key: 0,
            kind: M.value,
            editor: c.value,
            disabled: z.value,
            onBusy: g[5] || (g[5] = (L) => oe.value = L),
            onError: sa
          }, null, 8, ["kind", "editor", "disabled"])) : le("", !0),
          i(e(ce), {
            class: "hotw-reset",
            accent: e(de).outlined,
            disabled: z.value || !X.value,
            onClick: ue
          }, {
            default: k(() => [
              i(I, { name: "reset" }),
              U(" " + s(e(a)("Reset this foot")), 1)
            ]),
            _: 1
          }, 8, ["accent", "disabled"]),
          n("footer", Jn, [
            i(e(ce), {
              accent: e(de).secondary,
              disabled: z.value,
              onClick: g[6] || (g[6] = (L) => A(!1))
            }, {
              default: k(() => [
                i(I, { name: "close" }),
                U(" " + s(e(a)("Cancel")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled"]),
            i(e(ce), {
              accent: e(de).main,
              disabled: z.value,
              onClick: g[7] || (g[7] = (L) => A(!0))
            }, {
              default: k(() => [
                i(I, { name: "check" }),
                U(" " + s(e(a)("Save")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled"])
          ])
        ], 512), [
          [Oa, u.active]
        ])
      ], 8, ["to", "disabled"])) : le("", !0)
    ], 8, xn));
  }
}, Xn = ["aria-busy"], Qn = { class: "hotw-editor-primary" }, Zn = {
  key: 0,
  class: "hotw-empty"
}, eo = {
  key: 1,
  class: "hotw-setting hotw-setting-switch",
  "bng-nav-priority-container": ""
}, ao = { class: "hotw-setting-copy" }, to = ["data-hotw-icon"], lo = { class: "hotw-setting hotw-placement-card" }, no = { class: "hotw-edit-toggle" }, oo = {
  class: "hotw-setting hotw-setting-switch",
  "bng-nav-priority-container": ""
}, io = { class: "hotw-setting-copy" }, so = { class: "hotw-grid-wrap" }, uo = { class: "hotw-readout" }, ro = { class: "hotw-editor-options" }, co = {
  class: "hotw-section-title",
  "data-hotw-section": "setup",
  tabindex: "-1",
  "data-hotw-icon": "settings"
}, vo = ["disabled"], ho = {
  key: 0,
  class: "hotw-setting hotw-range-row",
  "bng-nav-priority-container": ""
}, fo = { class: "hotw-setting-copy" }, bo = { class: "hotw-range" }, mo = {
  class: "hotw-setting",
  "bng-nav-priority-container": ""
}, go = { class: "hotw-setting-copy" }, po = {
  class: "hotw-setting hotw-setting-switch",
  "bng-nav-priority-container": ""
}, wo = { class: "hotw-setting-copy" }, el = {
  __name: "LeverCalibration",
  props: { kind: { type: String, default: "lever" }, disabled: Boolean, confirmReset: Function, targetOnly: Boolean },
  emits: ["busy", "status", "edit-target"],
  setup(u, { expose: j, emit: m }) {
    const T = m, B = u, { events: w } = dt(), y = {
      lever: { api: "Lever", name: "gear lever", restored: "Default lever grip restored. Save to keep this change." },
      horn: { api: "Horn", name: "horn", restored: "Default horn position restored. Save to keep this change." },
      handbrake: { api: "Handbrake", name: "handbrake", restored: "Default handbrake grip restored. Save to keep this change." }
    }, c = K(() => y[B.kind]), f = d({ available: !1 }), H = d({}), p = d(null), C = d(!1), O = d("position"), ee = d(!1), M = d(null), F = d(B.kind), E = d(!1), W = d(!1), X = d(!1), q = K(() => E.value || X.value || B.disabled), D = { label: (v) => (v == null ? void 0 : v.label) || "", value: (v) => v == null ? void 0 : v.value }, R = [{ label: "Move", value: "position" }, { label: "Rotate", value: "rotation" }], J = K(() => {
      var v;
      return ((v = H.value[F.value]) == null ? void 0 : v[O.value === "rotation" ? "gripRotation" : "position"]) || [0, 0, 0];
    }), oe = K(() => O.value === "position" ? [0, 2, 1] : [2, 0, 1]), z = K(() => O.value === "rotation" && B.kind === "horn" ? [-1, -1, -1] : [-1, 1, -1]), be = K(() => O.value === "position" ? 0.5 : 180), Ie = K(() => (O.value === "position" ? 5e-3 : 2) * (ee.value ? 0.2 : 1)), Q = K(() => ({ left: 50 + J.value[oe.value[0]] / be.value * 46 * z.value[0] + "%", top: 50 - J.value[oe.value[1]] / be.value * 46 * z.value[1] + "%" })), re = (v) => JSON.parse(JSON.stringify(v)), S = (v, A) => Math.max(-A, Math.min(A, v)), ne = (v) => (v >= 0 ? "+" : "") + (v * (O.value === "position" ? 100 : 1)).toFixed(O.value === "position" ? 1 : 0) + (O.value === "position" ? " cm" : "°");
    let ae = !1, qe = null, Be = null, Ye = null, me = null, He = 0, Ce = null, Ee = null;
    const Ze = Aa("hotwMenuRequest")();
    function Fe(v, ...A) {
      return Ze(v.replace("Lever", c.value.api), ...A);
    }
    function Me(v) {
      if (!v || v.success === !1) throw Error((v == null ? void 0 : v.message) || "Please try again.");
      return v;
    }
    function ze(v, A = "info") {
      ae || w.emit("toastrMsg", { label: "hotw-lever-status", type: A, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[A] || "Status"), msg: a(v), config: { timeOut: A === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function Se(v) {
      ze(v.message || String(v), "error");
    }
    function se(v) {
      var A, ue, Pe;
      Me(v), !ae && (C.value = !0, f.value = v, T("status", v), v.values && (H.value = re(v.values)), (A = v.pedals) != null && A.some((Ae) => Ae.value === F.value) || (F.value = ((Pe = (ue = v.pedals) == null ? void 0 : ue[0]) == null ? void 0 : Pe.value) || B.kind));
    }
    function De(v, A = F.value, ue = O.value) {
      H.value[A][ue === "rotation" ? "gripRotation" : ue] = v.map((Pe) => S(Pe, ue === "position" ? 0.5 : 180)), Ne();
    }
    Je(() => E.value || X.value, (v) => T("busy", v));
    async function xe() {
      if (!(ae || q.value)) {
        E.value = !0;
        try {
          const v = Me(await Fe("openLeverEditor"));
          if (ae) {
            v.session && await Fe("closeLeverEditor", v.session, !1);
            return;
          }
          if (!v.session) throw Error(v.message || "Could not start editing.");
          se(v), p.value = v.session, Ee = null, F.value !== v.selected && Ne(), ze("Hand editing is ready.");
        } catch (v) {
          Se(v);
        } finally {
          ae || (E.value = !1);
        }
      }
    }
    function je(v) {
      v ? xe() : ze("Save or cancel your changes before leaving editing mode.", "warning");
    }
    function Re() {
      Be === null && !ae && (Be = requestAnimationFrame(() => {
        Be = null, ia();
      }));
    }
    function Xe(v) {
      !p.value || q.value || ae || (H.value[F.value].closure = Math.max(-1, Math.min(1, Number(v) / 100)), Ne());
    }
    function Ne() {
      !p.value || ae || (Ye = { id: p.value, values: re(H.value), pedal: F.value, revision: ++He }, Re());
    }
    function ia() {
      if (ae || me || !Ye) return;
      const v = Ye;
      Ye = null, W.value = !0;
      const A = Fe("previewLeverEditor", v.id, v.values, v.pedal).then(Me).then((ue) => {
        Ee = null, !ae && p.value === v.id && He === v.revision && se(ue);
      }).catch((ue) => {
        Ee = ue, Se(ue);
      }).finally(() => {
        me === A && (me = null), ae || (W.value = !1, Ye && Re());
      });
      me = A;
    }
    async function We() {
      for (Be !== null && (cancelAnimationFrame(Be), Be = null), ia(); me; )
        await me, Ye && ia();
      if (Ee) throw Ee;
    }
    function ea() {
      We().catch(() => {
      });
    }
    function Ke() {
      Ye = null, Be !== null && (cancelAnimationFrame(Be), Be = null);
    }
    async function sa(v, A = !1) {
      if (ae || !A && q.value || !p.value) return !1;
      E.value = !0;
      const ue = p.value;
      try {
        if (v ? await We() : (Ke(), me && await me), ae) return !1;
        const Pe = Me(await Fe("closeLeverEditor", ue, v));
        return p.value = null, se(Pe), ze(v ? "Hand configuration saved." : "Changes discarded.", v ? "success" : "info"), !0;
      } catch (Pe) {
        return Se(Pe), !1;
      } finally {
        ae || (E.value = !1);
      }
    }
    async function x() {
      if (ae || q.value || !p.value) return;
      const v = p.value, A = F.value;
      if (!(!B.confirmReset || !await B.confirmReset(c.value.name) || ae || p.value !== v || F.value !== A)) {
        E.value = !0, Ke();
        try {
          if (me && await me, ae) return;
          se(await Fe("resetLeverEditor", p.value, F.value)), Ee = null, ze(c.value.restored);
        } catch (ue) {
          Se(ue);
        } finally {
          ae || (E.value = !1);
        }
      }
    }
    async function N(v) {
      !p.value || ae || (await We(), se(Me(await Fe("setLeverEditorActive", p.value, v))));
    }
    function h(v) {
      ae || E.value || !p.value || v.button !== 0 || (v.preventDefault(), M.value.focus(), M.value.setPointerCapture(v.pointerId), Ce = { id: v.pointerId, rect: M.value.getBoundingClientRect(), base: [...J.value], x: v.clientX, y: v.clientY, axes: [...oe.value], directions: [...z.value], pedal: F.value, mode: O.value, extent: be.value, fine: ee.value }, X.value = !0, Z(v));
    }
    function Z(v) {
      const A = Ce;
      if (!A || A.id !== v.pointerId) return;
      const ue = [...A.base], Pe = A.rect.width * 0.46, Ae = A.rect.height * 0.46;
      ue[A.axes[0]] = S(A.fine ? A.base[A.axes[0]] + (v.clientX - A.x) / Pe * A.extent * 0.2 * A.directions[0] : (v.clientX - A.rect.left - A.rect.width / 2) / Pe * A.extent * A.directions[0], A.extent), ue[A.axes[1]] = S(A.fine ? A.base[A.axes[1]] - (v.clientY - A.y) / Ae * A.extent * 0.2 * A.directions[1] : -(v.clientY - A.rect.top - A.rect.height / 2) / Ae * A.extent * A.directions[1], A.extent), De(ue, A.pedal, A.mode);
    }
    function V(v) {
      !Ce || v && v.pointerId !== Ce.id || (Ce = null, X.value = !1, ea());
    }
    function la(v, A) {
      if (ae || q.value || !p.value) return;
      const ue = [...J.value], Pe = be.value * (ee.value ? 0.2 : 1);
      for (const [Ae, Ha] of [[0, v], [1, A]]) ue[oe.value[Ae]] = S(ue[oe.value[Ae]] + Ha * Pe * z.value[Ae], be.value);
      De(ue);
    }
    function P(v, A) {
      if (ae || q.value || !p.value) return;
      const ue = [...J.value];
      ue[oe.value[v]] = S(A * z.value[v], be.value), De(ue);
    }
    function Y(v) {
      const A = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [1, 1], ArrowDown: [1, -1] };
      if (!A[v.key] || E.value || !p.value) return;
      v.preventDefault(), v.stopPropagation();
      const [ue, Pe] = A[v.key], Ae = [...J.value];
      Ae[oe.value[ue]] = S(Ae[oe.value[ue]] + Pe * Ie.value * z.value[ue], be.value), De(Ae);
    }
    async function Ge() {
      if (!(ae || E.value || W.value || Ye || Ce))
        try {
          const v = Me(await Fe("getLeverSettings"));
          if (ae) return;
          if (v.key !== f.value.key || v.vehicleId !== f.value.vehicleId || v.side !== f.value.side || v.available !== f.value.available) {
            const A = p.value;
            p.value = null, Ke(), se(v), A && await Fe("closeLeverEditor", A, !1);
          } else p.value ? f.value = { ...f.value, pedals: v.pedals } : se(v);
        } catch (v) {
          Se(v);
        }
    }
    return j({ open: xe, close: sa, reset: x, session: p, setActive: N }), pa(() => {
      Ge(), qe = setInterval(Ge, 1e3);
    }), ha(() => {
      ae = !0, clearInterval(qe), Ke(), Ce = null, T("busy", !1), w.emit("toastrClose", "hotw-lever-status");
      const v = p.value;
      v && Promise.resolve(me).catch(() => {
      }).then(() => Fe("closeLeverEditor", v, !1)).catch(() => {
      });
    }), (v, A) => {
      var ue, Pe;
      return b(), _("div", {
        class: "hotw-body hotw-lever hotw-editor-layout",
        "aria-busy": E.value || W.value
      }, [
        n("div", Qn, [
          C.value && !f.value.available ? (b(), _("p", Zn, s(e(a)(f.value.message || "No gear lever found in this vehicle.")), 1)) : le("", !0),
          C.value && !f.value.available ? (b(), _("div", eo, [
            n("div", ao, [
              n("strong", null, [
                i(I, { name: "edit" }),
                U(s(e(a)("Editing mode")), 1)
              ]),
              n("span", null, s(e(a)("Choose a different vehicle point for this control.")), 1)
            ]),
            i(e(he), {
              "model-value": u.targetOnly,
              disabled: q.value,
              "aria-label": e(a)("Enable hand editing"),
              "onUpdate:modelValue": A[0] || (A[0] = (Ae) => Ae ? T("edit-target") : je(!1))
            }, null, 8, ["model-value", "disabled", "aria-label"])
          ])) : le("", !0),
          !C.value || f.value.available ? (b(), _(ta, { key: 2 }, [
            n("h3", {
              class: "hotw-section-title",
              "data-hotw-section": "position",
              tabindex: "-1",
              "data-hotw-icon": O.value === "position" ? "move" : "rotate"
            }, [
              i(I, {
                name: O.value === "position" ? "move" : "rotate"
              }, null, 8, ["name"]),
              n("span", null, s(e(a)(O.value === "position" ? "Position" : "Rotation")), 1)
            ], 8, to),
            n("div", lo, [
              n("div", no, [
                n("div", oo, [
                  n("div", io, [
                    n("strong", null, [
                      i(I, { name: "edit" }),
                      U(s(e(a)("Editing mode")), 1)
                    ]),
                    n("span", null, s(e(a)("Turn on to adjust the hand position.")), 1)
                  ]),
                  i(e(he), {
                    "model-value": !!p.value,
                    disabled: q.value || !f.value.available,
                    "aria-label": e(a)("Enable hand editing"),
                    "onUpdate:modelValue": je
                  }, null, 8, ["model-value", "disabled", "aria-label"])
                ])
              ]),
              n("div", {
                class: fe(["hotw-setting-copy", { "hotw-disabled": !p.value || E.value }])
              }, [
                n("strong", null, s(e(a)("Adjustment")), 1),
                n("span", null, s(e(a)("Drag the grid in any direction. Use the slider for {axis}.", { axis: e(a)((O.value === "position" ? "depth" : "twist") == "depth" ? "Depth" : "Twist") })), 1)
              ], 2),
              n("div", {
                class: fe(["hotw-editor", { "hotw-disabled": !p.value || E.value }])
              }, [
                n("div", so, [
                  i(Ct, {
                    ref_key: "grid",
                    ref: M,
                    class: "hotw-grid",
                    disabled: !p.value || q.value,
                    onMove: la,
                    onFinish: ea,
                    tabindex: !p.value || E.value ? -1 : 0,
                    "aria-disabled": !p.value || E.value,
                    role: "group",
                    "aria-label": e(a)("Hand placement grid"),
                    onKeydown: Y,
                    onPointerdown: h,
                    onPointermove: Z,
                    onPointerup: V,
                    onPointercancel: V,
                    onLostpointercapture: V
                  }, {
                    default: k(() => [
                      n("span", {
                        class: "hotw-point",
                        style: wa(Q.value)
                      }, null, 4)
                    ]),
                    _: 1
                  }, 8, ["disabled", "tabindex", "aria-disabled", "aria-label"]),
                  n("div", uo, [
                    n("span", null, [
                      U(s(e(a)("Horizontal")) + " ", 1),
                      n("b", null, s(e(a)(ne(J.value[oe.value[0]] * z.value[0]))), 1)
                    ]),
                    n("span", null, [
                      U(s(e(a)("Vertical")) + " ", 1),
                      n("b", null, s(e(a)(ne(J.value[oe.value[1]] * z.value[1]))), 1)
                    ])
                  ])
                ]),
                i(It, {
                  vector: J.value,
                  axes: oe.value,
                  directions: z.value,
                  extent: be.value,
                  step: Ie.value,
                  rotation: O.value === "rotation",
                  disabled: !p.value || q.value,
                  format: ne,
                  label: e(a)("Hand"),
                  onAxis: P,
                  onChange: ea
                }, null, 8, ["vector", "axes", "directions", "extent", "step", "rotation", "disabled", "label"])
              ], 2)
            ])
          ], 64)) : le("", !0)
        ]),
        we((b(), _("div", ro, [
          n("h3", co, [
            i(I, { name: "settings" }),
            n("span", null, s(e(a)("Setup")), 1)
          ]),
          rt(v.$slots, "placement"),
          f.value.available ? (b(), _("fieldset", {
            key: 0,
            class: fe(["hotw-options", { "hotw-disabled": !p.value || q.value }]),
            disabled: !p.value || q.value
          }, [
            u.kind !== "horn" ? (b(), _("div", ho, [
              n("div", fo, [
                n("strong", null, [
                  i(I, { name: "hand" }),
                  U(s(e(a)("Hand closure")), 1)
                ]),
                n("span", null, s(e(a)("Open or close the hand around the lever.")), 1)
              ]),
              n("div", bo, [
                i(xa, {
                  "model-value": Math.round((((ue = H.value[F.value]) == null ? void 0 : ue.closure) || 0) * 100),
                  min: "-100",
                  max: "100",
                  step: "1",
                  disabled: !p.value || q.value,
                  "aria-label": e(a)("Lever hand closure"),
                  "onUpdate:modelValue": Xe,
                  onChange: ea
                }, null, 8, ["model-value", "disabled", "aria-label"]),
                n("output", null, s(e(a)(Math.round((((Pe = H.value[F.value]) == null ? void 0 : Pe.closure) || 0) * 100))) + "%", 1)
              ])
            ])) : le("", !0),
            n("div", mo, [
              n("div", go, [
                n("strong", null, [
                  i(I, { name: "move" }),
                  U(s(e(a)("Edit mode")), 1)
                ]),
                n("span", null, s(e(a)("Move the contact point or adjust the grip angle.")), 1)
              ]),
              i(Ba, {
                modelValue: O.value,
                "onUpdate:modelValue": A[1] || (A[1] = (Ae) => O.value = Ae),
                options: R,
                config: D,
                disabled: !p.value || q.value,
                "aria-label": e(a)("Hand edit mode")
              }, null, 8, ["modelValue", "disabled", "aria-label"])
            ]),
            n("div", po, [
              n("div", wo, [
                n("strong", null, [
                  i(I, { name: "fine" }),
                  U(s(e(a)("Fine adjustment")), 1)
                ]),
                n("span", null, s(e(a)("Use smaller movement steps.")), 1)
              ]),
              i(e(he), {
                modelValue: ee.value,
                "onUpdate:modelValue": A[2] || (A[2] = (Ae) => ee.value = Ae),
                disabled: !p.value || q.value,
                "aria-label": e(a)("Fine hand adjustment")
              }, null, 8, ["modelValue", "disabled", "aria-label"])
            ])
          ], 10, vo)) : le("", !0),
          rt(v.$slots, "tail")
        ])), [
          [
            e(Da),
            !!v.$slots.tail,
            void 0,
            { force: !0 }
          ]
        ])
      ], 8, Xn);
    };
  }
}, yo = { class: "hotw-color-lightness" }, ko = ["for"], _o = { class: "hotw-color-readout" }, Co = {
  __name: "ColorWheel",
  props: { modelValue: { type: Object, required: !0 }, disabled: Boolean, label: { type: String, required: !0 }, id: { type: String, required: !0 } },
  emits: ["update:modelValue"],
  setup(u, { emit: j }) {
    const m = u, T = j;
    let B = null;
    function w(M) {
      m.disabled || T("update:modelValue", { ...m.modelValue, ...M, mode: "colorize" });
    }
    function y(M, F) {
      const E = m.modelValue.hue * Math.PI / 180;
      let W = -Math.sin(E) * m.modelValue.strength + M, X = Math.cos(E) * m.modelValue.strength - F;
      const q = Math.hypot(W, X);
      q > 1 && (W /= q, X /= q), w({ hue: (Math.atan2(-W, X) * 180 / Math.PI + 360) % 360, strength: Math.min(1, q) });
    }
    const c = K(() => {
      const M = m.modelValue.hue * Math.PI / 180, F = m.modelValue.strength;
      return { left: 50 - Math.sin(M) * F * 48 + "%", top: 50 + Math.cos(M) * F * 48 + "%" };
    }), f = K(() => `hsl(${m.modelValue.hue} ${m.modelValue.strength * 100}% ${50 + m.modelValue.lightness * 50}%)`);
    function H(M) {
      const F = M.currentTarget.getBoundingClientRect(), E = (M.clientX - F.left - F.width / 2) / (F.width / 2), W = (M.clientY - F.top - F.height / 2) / (F.height / 2);
      w({ hue: (Math.atan2(-E, W) * 180 / Math.PI + 360) % 360, strength: Math.min(1, Math.hypot(E, W)) });
    }
    function p(M) {
      m.disabled || M.button !== 0 || (M.preventDefault(), B = M.pointerId, M.currentTarget.setPointerCapture(B), H(M));
    }
    function C(M) {
      B === M.pointerId && H(M);
    }
    function O(M) {
      B === M.pointerId && (B = null, M.currentTarget.hasPointerCapture(M.pointerId) && M.currentTarget.releasePointerCapture(M.pointerId));
    }
    function ee(M) {
      let F;
      switch (M.key) {
        case "ArrowLeft":
          F = { hue: (m.modelValue.hue + 359) % 360 };
          break;
        case "ArrowRight":
          F = { hue: (m.modelValue.hue + 1) % 360 };
          break;
        case "ArrowUp":
          F = { strength: Math.min(1, m.modelValue.strength + 0.02) };
          break;
        case "ArrowDown":
          F = { strength: Math.max(0, m.modelValue.strength - 0.02) };
          break;
        case "Home":
          F = { strength: 0 };
          break;
        case "End":
          F = { strength: 1 };
          break;
        default:
          return;
      }
      M.preventDefault(), w(F);
    }
    return (M, F) => (b(), _("div", {
      class: fe(["hotw-color-picker", { "hotw-disabled": u.disabled }])
    }, [
      i(Ct, {
        class: "hotw-color-disc",
        disabled: u.disabled,
        "aria-label": e(a)("{group} color", { group: e(a)(u.label) }),
        onMove: y,
        onPointerdown: p,
        onPointermove: C,
        onPointerup: O,
        onPointercancel: O,
        onLostpointercapture: O,
        onKeydown: ee
      }, {
        default: k(() => [
          n("span", {
            class: "hotw-color-dot",
            style: wa(c.value)
          }, null, 4)
        ]),
        _: 1
      }, 8, ["disabled", "aria-label"]),
      n("div", yo, [
        n("label", { for: u.id }, s(e(a)("Brightness")), 9, ko),
        i(xa, {
          id: u.id,
          min: "-1",
          max: "1",
          step: ".01",
          value: u.modelValue.lightness,
          disabled: u.disabled,
          "aria-label": e(a)("{group} brightness", { group: e(a)(u.label) }),
          onInput: F[0] || (F[0] = (E) => w({ lightness: Number(E.target.value) }))
        }, null, 8, ["id", "value", "disabled", "aria-label"]),
        n("output", null, s(e(a)(Math.round(u.modelValue.lightness * 100))) + "%", 1)
      ]),
      n("div", _o, [
        n("span", null, s(e(a)("Selected color")), 1),
        n("span", {
          class: "hotw-color-swatch",
          style: wa({ background: f.value }),
          "aria-hidden": "true"
        }, null, 4)
      ])
    ], 2));
  }
}, Mo = ["aria-busy"], So = { class: "hotw-color-intro" }, xo = { class: "hotw-setting-copy" }, Vo = { class: "hotw-color-buttons" }, $o = {
  key: 1,
  class: "hotw-color-unavailable"
}, Bo = {
  __name: "CharacterColors",
  props: { character: String, disabled: Boolean, confirmReset: Function },
  emits: ["busy"],
  setup(u, { emit: j }) {
    const m = u, T = j, { events: B } = dt(), w = [{ id: "clothing", label: "Clothing & accessories", icon: "body", description: "Change the outfit without changing skin or hair." }, { id: "skin", label: "Skin & hair", icon: "head", description: "Change skin and hair without changing the outfit." }], y = () => ({ hue: 0, strength: 0, lightness: 0, mode: "colorize" }), c = (Q) => JSON.parse(JSON.stringify(Q)), f = d({ clothing: y(), skin: y() }), H = d(c(f.value)), p = d({ clothing: !0, skin: !0 }), C = d(!1), O = d(!1);
    let ee = !1, M = null, F = 0, E = !1;
    const W = Aa("hotwMenuRequest")();
    function X(Q) {
      C.value = Q, T("busy", Q);
    }
    function q(Q, re = "error") {
      ee || B.emit("toastrMsg", { label: "hotw-color-status", type: re, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[re] || "Status"), msg: a(Q), config: { timeOut: re === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function D(Q) {
      if (!Q || Q.success === !1) throw Error((Q == null ? void 0 : Q.message) || "Could not load character colors.");
      return Q;
    }
    function R(Q) {
      return JSON.stringify(f.value[Q]) !== JSON.stringify(H.value[Q]);
    }
    function J(Q) {
      const re = H.value[Q];
      return re.strength === 0 && re.lightness === 0 && !R(Q);
    }
    function oe() {
      clearTimeout(M), M = setTimeout(z, 180);
    }
    async function z() {
      const Q = ++F;
      try {
        const re = D(await W("getCharacterColors"));
        if (ee || Q !== F || re.character !== m.character) return;
        if (p.value = re.available, O.value = !1, re.busy) {
          X(!0), oe();
          return;
        }
        X(!1), H.value = c(re.values), f.value = c(re.values), E && (E = !1, re.error ? q(re.error) : q("Character colors saved.", "success"));
      } catch (re) {
        ee || (O.value = !0, E = !1, X(!1), q(re.message));
      }
    }
    async function be(Q) {
      if (!(C.value || m.disabled)) {
        X(!0), E = !0;
        try {
          D(await W("applyCharacterColor", Q, c(f.value[Q]))), oe();
        } catch (re) {
          E = !1, X(!1), q(re.message);
        }
      }
    }
    async function Ie(Q) {
      if (C.value || m.disabled) return;
      const re = m.character, S = Q === "skin" ? "skin and hair colors" : "clothing and accessory colors";
      !m.confirmReset || !await m.confirmReset(S) || ee || m.character !== re || (f.value[Q] = y(), await be(Q));
    }
    return Je(() => m.character, () => {
      clearTimeout(M), E = !1, z();
    }), pa(z), ha(() => {
      ee = !0, F++, clearTimeout(M), B.emit("toastrClose", "hotw-color-status");
    }), (Q, re) => (b(), _("div", {
      class: "hotw-color-settings",
      "aria-busy": C.value
    }, [
      n("p", So, s(e(a)("Choose a color, then Apply. Each choice is saved for this character.")), 1),
      (b(), _(ta, null, Sa(w, (S) => n("div", {
        key: S.id,
        class: "hotw-setting hotw-color-card"
      }, [
        n("div", xo, [
          n("strong", null, [
            i(I, {
              name: S.icon
            }, null, 8, ["name"]),
            U(s(e(a)(S.label)), 1)
          ]),
          n("span", null, s(e(a)(S.description)), 1)
        ]),
        p.value[S.id] ? (b(), _(ta, { key: 0 }, [
          i(Co, {
            modelValue: f.value[S.id],
            "onUpdate:modelValue": (ne) => f.value[S.id] = ne,
            label: S.label,
            id: "hotw-color-" + S.id,
            disabled: u.disabled || C.value
          }, null, 8, ["modelValue", "onUpdate:modelValue", "label", "id", "disabled"]),
          n("div", Vo, [
            i(e(ce), {
              accent: e(de).outlined,
              disabled: u.disabled || C.value || J(S.id),
              "aria-label": e(a)("Restore {group} color", { group: e(a)(S.label) }),
              onClick: (ne) => Ie(S.id)
            }, {
              default: k(() => [
                i(I, { name: "reset" }),
                U(" " + s(e(a)("Original")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled", "aria-label", "onClick"]),
            i(e(ce), {
              accent: e(de).secondary,
              disabled: u.disabled || C.value || !R(S.id),
              "aria-label": e(a)("Apply {group} color", { group: e(a)(S.label) }),
              onClick: (ne) => be(S.id)
            }, {
              default: k(() => [
                U(s(e(a)("Apply color")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled", "aria-label", "onClick"])
          ])
        ], 64)) : (b(), _("p", $o, s(e(a)(S.id === "skin" ? "This character has no skin or hair." : "This character has no clothing or accessories.")), 1))
      ])), 64)),
      O.value ? (b(), _e(e(ce), {
        key: 0,
        accent: e(de).secondary,
        disabled: C.value,
        onClick: z
      }, {
        default: k(() => [
          U(s(e(a)("Try again")), 1)
        ]),
        _: 1
      }, 8, ["accent", "disabled"])) : le("", !0)
    ], 8, Mo));
  }
}, Eo = { class: "hub-dialog-header" }, Po = { class: "hub-folder-card" }, Ao = {
  key: 0,
  class: "hub-cache-warning",
  role: "status"
}, Ho = { class: "hub-dialog-actions" }, Ro = {
  key: 1,
  class: "hub-cache-warning",
  role: "status"
}, To = { key: 2 }, Io = {
  key: 3,
  class: "hub-folder-editor"
}, Lo = { for: "hotw-folder-path" }, Fo = ["disabled"], No = {
  key: 0,
  class: "hub-cache-warning",
  role: "status"
}, Uo = { class: "hub-dialog-actions" }, Oo = {
  key: 1,
  class: "hub-folder-browser"
}, Do = { class: "hub-dialog-actions" }, qo = { class: "hub-folder-list" }, zo = ["role"], jo = { class: "hub-dialog-footer" }, Wo = {
  __name: "HubConnection",
  props: { info: { type: Object, required: !0 } },
  emits: ["close"],
  setup(u, { emit: j }) {
    const m = u, T = j, B = Aa("hotwMenuRequest")(), w = d(null), y = d({ ...m.info }), c = d(m.info.relative || ""), f = d(null), H = d(null), p = d(!1), C = d(!1), O = d(m.info.message || ""), ee = d(!!m.info.message);
    pa(() => w.value.showModal());
    function M() {
      return C.value || (w.value.close(), T("close")), !1;
    }
    async function F(D, ...R) {
      if (!C.value) {
        C.value = !0, O.value = "", ee.value = !1;
        try {
          const J = await B(D, ...R);
          if (!(J != null && J.success)) throw Error((J == null ? void 0 : J.message) || "Could not connect HOTW Hub to BeamNG.drive.");
          return J;
        } catch (J) {
          ee.value = !0, O.value = J.message;
        } finally {
          C.value = !1;
        }
      }
    }
    Je(c, async (D) => {
      f.value = null;
      try {
        const R = await B("previewCharacterFolder", D);
        c.value === D && (R != null && R.success) && (f.value = R);
      } catch {
      }
    });
    function E(D) {
      c.value = D, H.value = null;
    }
    async function W(D) {
      const R = await F("browseCharacterFolders", D);
      R && (H.value = R);
    }
    async function X() {
      const D = await F("changeCharacterFolder", c.value);
      D && (y.value = { ...y.value, ...D }, c.value = D.relative, p.value = !1, H.value = null, f.value = null, ee.value = !!D.message, O.value = D.message || "Characters folder saved. Copy a new connection link to use this folder in HOTW Hub.");
    }
    async function q() {
      const D = await F("copyCharacterHubLink");
      D && (O.value = D.message || "HOTW Hub link copied. Keep BeamNG.drive open.");
    }
    return (D, R) => {
      var J;
      return we((b(), _("dialog", {
        ref_key: "dialog",
        ref: w,
        class: "hotw-hub-dialog",
        "aria-labelledby": "hotw-hub-title",
        onCancel: ln(M, ["prevent"])
      }, [
        n("header", Eo, [
          n("div", null, [
            R[7] || (R[7] = n("h2", { id: "hotw-hub-title" }, "HOTW Hub", -1)),
            n("p", null, s(e(a)("Copy the connection link, open your browser, and paste the link into the address bar.")), 1),
            n("p", null, s(e(a)("HOTW Hub uses a temporary connection to this game. Keep BeamNG.drive open while managing characters.")), 1)
          ]),
          i(e(ce), {
            accent: e(de).outlined,
            "aria-label": e(a)("Close"),
            disabled: C.value,
            onClick: M
          }, {
            default: k(() => [
              i(I, { name: "close" })
            ]),
            _: 1
          }, 8, ["accent", "aria-label", "disabled"])
        ]),
        n("section", Po, [
          n("h3", null, s(e(a)("Download destination")), 1),
          n("code", null, s(y.value.path), 1),
          y.value.cacheRisk ? (b(), _("p", Ao, s(e(a)("BeamNG may remove characters from this folder when you clear its cache.")), 1)) : le("", !0),
          n("div", Ho, [
            i(e(ce), {
              accent: e(de).secondary,
              disabled: C.value,
              onClick: R[0] || (R[0] = (oe) => F("openCharacterFolder"))
            }, {
              default: k(() => [
                U(s(e(a)("Open characters folder")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled"]),
            y.value.canChangeFolder ? (b(), _e(e(ce), {
              key: 0,
              accent: e(de).outlined,
              "aria-expanded": p.value,
              disabled: C.value,
              onClick: R[1] || (R[1] = (oe) => p.value = !p.value)
            }, {
              default: k(() => [
                U(s(e(a)("Change folder")), 1)
              ]),
              _: 1
            }, 8, ["accent", "aria-expanded", "disabled"])) : le("", !0)
          ]),
          y.value.customFolderUnavailable ? (b(), _("p", Ro, s(e(a)("This addon uses the default folder until it is updated.")), 1)) : le("", !0),
          y.value.canChangeFolder ? le("", !0) : (b(), _("p", To, s(e(a)("Open HOTW Hub and select Update addon to enable custom folders.")), 1)),
          p.value ? (b(), _("div", Io, [
            n("label", Lo, s(e(a)("New folder")), 1),
            we(n("input", {
              id: "hotw-folder-path",
              "onUpdate:modelValue": R[2] || (R[2] = (oe) => c.value = oe),
              type: "text",
              spellcheck: "false",
              disabled: C.value
            }, null, 8, Fo), [
              [nn, c.value]
            ]),
            n("p", null, s(e(a)("Choose a folder inside the BeamNG user folder.")), 1),
            (J = f.value) != null && J.cacheRisk && !y.value.cacheRisk ? (b(), _("p", No, s(e(a)("BeamNG may remove characters from this folder when you clear its cache.")), 1)) : le("", !0),
            n("div", Uo, [
              i(e(ce), {
                accent: e(de).outlined,
                disabled: C.value,
                onClick: R[3] || (R[3] = (oe) => W(""))
              }, {
                default: k(() => [
                  U(s(e(a)("Browse folders")), 1)
                ]),
                _: 1
              }, 8, ["accent", "disabled"]),
              i(e(ce), {
                accent: e(de).outlined,
                disabled: C.value,
                onClick: R[4] || (R[4] = (oe) => E(y.value.recommended))
              }, {
                default: k(() => [
                  U(s(e(a)("Use recommended folder")), 1)
                ]),
                _: 1
              }, 8, ["accent", "disabled"])
            ]),
            H.value ? (b(), _("div", Oo, [
              n("div", Do, [
                i(e(ce), {
                  accent: e(de).outlined,
                  disabled: C.value || !H.value.relative,
                  onClick: R[5] || (R[5] = (oe) => W(H.value.parent))
                }, {
                  default: k(() => [
                    i(I, { name: "chevron-left" }),
                    U(" " + s(e(a)("Parent folder")), 1)
                  ]),
                  _: 1
                }, 8, ["accent", "disabled"]),
                i(e(ce), {
                  accent: e(de).secondary,
                  disabled: C.value || !H.value.selectable,
                  onClick: R[6] || (R[6] = (oe) => E(H.value.relative))
                }, {
                  default: k(() => [
                    U(s(e(a)("Select folder")), 1)
                  ]),
                  _: 1
                }, 8, ["accent", "disabled"])
              ]),
              n("code", null, "/" + s(H.value.relative), 1),
              we((b(), _("div", qo, [
                (b(!0), _(ta, null, Sa(H.value.entries, (oe) => (b(), _e(e(ce), {
                  key: oe,
                  accent: e(de).outlined,
                  disabled: C.value,
                  onClick: (z) => W(oe)
                }, {
                  default: k(() => [
                    U(s(oe.split("/").at(-1)), 1)
                  ]),
                  _: 2
                }, 1032, ["accent", "disabled", "onClick"]))), 128))
              ])), [
                [
                  e(Da),
                  void 0,
                  void 0,
                  { force: !0 }
                ]
              ])
            ])) : le("", !0),
            n("p", null, s(e(a)("Installed characters will move to the new folder.")), 1),
            i(e(ce), {
              accent: e(de).main,
              disabled: C.value || !c.value.trim(),
              onClick: X
            }, {
              default: k(() => [
                U(s(e(a)("Save folder")), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled"])
          ])) : le("", !0)
        ]),
        O.value ? (b(), _("p", {
          key: 0,
          role: ee.value ? "alert" : "status",
          class: fe({ "hub-cache-warning": ee.value })
        }, s(e(a)(O.value)), 11, zo)) : le("", !0),
        n("footer", jo, [
          i(e(ce), {
            accent: e(de).secondary,
            disabled: C.value,
            onClick: M
          }, {
            default: k(() => [
              U(s(e(a)("Close")), 1)
            ]),
            _: 1
          }, 8, ["accent", "disabled"]),
          i(e(ce), {
            accent: e(de).main,
            disabled: C.value,
            onClick: q
          }, {
            default: k(() => [
              U(s(e(a)("Copy connection link")), 1)
            ]),
            _: 1
          }, 8, ["accent", "disabled"])
        ])
      ], 32)), [
        [e(tl), { scopeId: "hotw-hub-connection", activateOnMount: !0, trapPolicy: "controller-only" }],
        [e(fa), M, "back"]
      ]);
    };
  }
}, al = {
  __name: "PassengerToggle",
  props: { modelValue: Boolean, disabled: Boolean, busy: Boolean, label: String },
  emits: ["update:modelValue"],
  setup(u) {
    return (j, m) => (b(), _e(e(ce), {
      class: fe(["hotw-passenger-toggle", { "is-allowed": u.modelValue, "is-saving": u.busy && !u.disabled }]),
      accent: e(de).base,
      "aria-label": u.label,
      "aria-pressed": !!u.modelValue,
      "aria-busy": u.busy || void 0,
      disabled: u.disabled || u.busy,
      onClick: m[0] || (m[0] = (T) => j.$emit("update:modelValue", !u.modelValue))
    }, {
      default: k(() => [
        i(I, { name: "seat" })
      ]),
      _: 1
    }, 8, ["class", "accent", "aria-label", "aria-pressed", "aria-busy", "disabled"]));
  }
};
function El(u) {
  u && typeof u.focus == "function" && u.focus();
}
const Ko = ["aria-busy"], Go = { class: "hotw-editor-primary hotw-character-list" }, Jo = {
  class: "hotw-section-title",
  "data-hotw-section": "characters",
  tabindex: "-1",
  "data-hotw-icon": "character"
}, Yo = ["aria-label"], Xo = ["aria-pressed", "onFocus", "aria-label", "aria-describedby", "disabled", "onClick"], Qo = { class: "hotw-character-image" }, Zo = ["src", "alt"], ei = { class: "hotw-character-details" }, ai = { class: "hotw-character-name" }, ti = ["id"], li = { class: "hotw-character-badges" }, ni = ["aria-hidden", "role", "title", "aria-label"], oi = ["disabled"], ii = { class: "hotw-character-image" }, si = { class: "hotw-character-details" }, ui = { class: "hotw-character-name" }, ri = {
  key: 1,
  class: "hotw-character-card hotw-character-download hotw-character-notice"
}, di = { class: "hotw-character-image" }, ci = { class: "hotw-character-details" }, vi = { class: "hotw-character-name" }, hi = { class: "hotw-character-author" }, fi = ["aria-label"], bi = {
  class: "hotw-character-page-number",
  "aria-live": "polite"
}, mi = { class: "hotw-editor-options" }, gi = ["aria-label"], pi = {
  class: "hotw-section-title",
  "data-hotw-section": "passengers",
  tabindex: "-1",
  "data-hotw-icon": "passengers"
}, wi = { class: "hotw-passenger-description" }, yi = ["aria-label"], ki = {
  class: "hotw-car-art",
  "aria-hidden": "true"
}, _i = ["aria-label", "aria-pressed", "disabled", "onClick"], Ci = { key: 0 }, Mi = {
  key: 1,
  class: "hotw-passenger-description"
}, Si = { class: "hotw-options" }, xi = { class: "hotw-setting-copy" }, Vi = { class: "hotw-bend-controls" }, $i = { class: "hotw-range" }, Bi = { class: "hotw-setting-copy" }, Ei = { class: "hotw-bend-controls" }, Pi = { class: "hotw-range" }, Ai = ["aria-label"], Hi = {
  class: "hotw-section-title",
  "data-hotw-section": "colors",
  tabindex: "-1",
  "data-hotw-icon": "palette"
}, _t = 6, Ri = {
  __name: "CharacterPanel",
  props: { disabled: Boolean, confirmReset: Function },
  emits: ["busy", "passenger-state"],
  setup(u, { emit: j }) {
    const m = u, T = j, { events: B } = dt(), w = d([]), y = d("default"), c = d(!1), f = d(!1), H = d([]), p = Aa("hotwMenuPlayer").value, C = K(() => {
      var x;
      return ((x = H.value.find((N) => N.player === p)) == null ? void 0 : x.character) || y.value;
    }), O = K(() => {
      if (!H.value.length) return { [y.value]: {} };
      const x = /* @__PURE__ */ new Map();
      for (const N of H.value)
        x.has(N.character) || x.set(N.character, []), x.get(N.character).push(N);
      return Object.fromEntries([...x].map(([N, h]) => {
        const Z = h.map((V, la) => `${V.color} ${la * 100 / h.length}% ${(la + 1) * 100 / h.length}%`);
        return [N, { style: { background: h.length === 1 ? h[0].color : `conic-gradient(${Z.join(", ")})` }, label: h.map((V) => V.label || a("Player {number}", { number: V.player + 1 })).join(", ") }];
      }));
    }), ee = d(!1), M = d(1), F = d(null), E = d(null), W = K(() => Math.max(1, Math.ceil((w.value.length + 1) / _t))), X = K(() => w.value.slice((M.value - 1) * _t, M.value * _t)), q = K(() => w.value.length > 0 && M.value === W.value), D = K(() => w.value.length + 1 <= 3 ? 3 : _t), R = K(() => w.value.length ? D.value - X.value.length - Number(q.value) : 0), J = d(null), { isControllerUsed: oe } = Pl(), z = d(!1), be = d({ seats: [], rows: 0, allowed: {}, frontHeight: 0, rearHeight: 0 }), Ie = d(0), Q = d(0);
    let re = !1, S = !1, ne = !1, ae = null, qe = null, Be = !1, Ye = 0;
    const me = d(null);
    let He = !1, Ce = !1;
    const Ee = Aa("hotwMenuRequest")();
    function Ze(x, N = "info", h = !1) {
      ne || B.emit("toastrMsg", { label: "hotw-character-status", type: N, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[N] || "Status"), msg: a(x), config: { timeOut: h ? 0 : N === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function Fe(x) {
      if (!x || x.success === !1) throw Error((x == null ? void 0 : x.message) || "Could not load characters.");
      if (ne) return;
      const N = w.value.length === 0;
      if (w.value = x.characters, ee.value = x.hubAvailable === !0, y.value = x.selected, H.value = (x.players || []).map((h) => ({
        ...h,
        color: /^#[0-9a-f]{6}$/i.test(h.color || "") ? h.color : "var(--accent)",
        label: h.label
      })), N) {
        const h = w.value.findIndex((Z) => Z.id === C.value);
        M.value = h < 0 ? 1 : Math.floor(h / _t) + 1;
      } else M.value = Math.min(M.value, W.value);
      f.value = !1;
    }
    async function Me(x) {
      const N = M.value + x;
      if (c.value || z.value || m.disabled || N < 1 || N > W.value || (M.value = N, !oe.value || N !== 1 && N !== W.value)) return;
      await Ma();
      const h = N === 1 ? E.value : F.value;
      h != null && h.$el && El(h.$el);
    }
    async function ze() {
      if (!(He || me.value || !ee.value)) {
        He = !0;
        try {
          const x = await Ee("getCharacterHubInfo");
          if (ne) return;
          if ((x == null ? void 0 : x.success) !== !0) throw Error((x == null ? void 0 : x.message) || "Could not connect HOTW Hub to BeamNG.drive.");
          me.value = x;
        } catch (x) {
          Ze(x.message || String(x), "error");
        } finally {
          He = !1;
        }
      }
    }
    function Se(x) {
      c.value = x, T("busy", x || z.value), xe();
    }
    function se(x) {
      z.value = x, T("busy", x || c.value), xe();
    }
    function De() {
      Ce = !0, xe();
    }
    function xe() {
      !Ce || c.value || z.value || ne || (Ce = !1, je(!1));
    }
    async function je(x = !0) {
      if (!c.value) {
        c.value = !0;
        try {
          const N = new Promise((h, Z) => {
            ae = setTimeout(() => Z(Error("Could not load characters. Please try again.")), 8e3);
          });
          Fe(await Promise.race([Ee(x ? "refreshCharacterDownloads" : "getCharacters"), N])), await Xe();
        } catch (N) {
          ne || (f.value = !0, Ze(N.message, "error"));
        } finally {
          clearTimeout(ae), ae = null, ne || Se(!1);
        }
      }
    }
    function Re(x) {
      if (!x || x.success === !1) throw Error((x == null ? void 0 : x.message) || "Could not load passengers.");
      if (ne) return;
      const N = re && Math.abs(Ie.value / 100 - (be.value.frontHeight || 0)) > 1e-5, h = S && Math.abs(Q.value / 100 - (be.value.rearHeight || 0)) > 1e-5;
      N || (Ie.value = Math.round((x.frontHeight || 0) * 100), re = !0), h || (Q.value = Math.round((x.rearHeight || 0) * 100), S = !0), be.value = x, T("passenger-state", x);
    }
    async function Xe() {
      if (ne || Be) return;
      const x = Ye;
      Be = !0;
      try {
        const N = await Ee("getPassengers");
        x === Ye && Re(N);
      } finally {
        Be = !1;
      }
    }
    async function Ne(x, N, h) {
      if (ne || c.value || z.value || m.disabled) return;
      const Z = document.activeElement;
      Ye++, Se(!0);
      try {
        if (await Ma(), await new Promise((V) => requestAnimationFrame(() => requestAnimationFrame(V))), ne) return;
        Re(await Ee(x, ...N)), Ze(h, "success");
      } catch (V) {
        Ze(V.message, "error");
      } finally {
        ne || (Se(!1), await Ma(), oe.value && (Z != null && Z.isConnected) && El(Z));
      }
    }
    function ia() {
      return Ne("setFrontPassengerHeight", [Ie.value / 100], "Front passenger height applied.");
    }
    function We() {
      return Ne("setRearPassengerHeight", [Q.value / 100], "Rear passenger height applied.");
    }
    function ea(x) {
      return Ne("setPassengerSeat", [x.id, !x.enabled], x.enabled ? "Passenger removed." : "Passenger added.");
    }
    function Ke(x) {
      const N = !be.value.allowed[x.id];
      return Ne("setPassengerCharacterAllowed", [x.id, N], N ? "Character allowed as passenger." : "Character excluded from passenger selection.");
    }
    async function sa(x) {
      if (c.value || z.value || m.disabled || x.id === C.value) return;
      const N = document.activeElement;
      Se(!0), Ze("Loading character, please wait...", "info", !0);
      try {
        if (await Ma(), await new Promise((h) => requestAnimationFrame(() => requestAnimationFrame(h))), ne) return;
        Fe(await Ee("selectCharacter", x.id)), Ze("Character applied.", "success");
      } catch (h) {
        Ze(h.message, "error");
      } finally {
        ne || (Se(!1), await Ma(), oe.value && (N != null && N.isConnected) && N.focus({ preventScroll: !0 }));
      }
    }
    return pa(() => {
      B.on("HotwCharactersChanged", De), B.on("HotwSplitScreenChanged", De), je(), qe = setInterval(() => {
        !c.value && !z.value && !m.disabled && Xe().catch(() => {
        });
      }, 1500);
    }), ha(() => {
      ne = !0, B.off("HotwCharactersChanged", De), B.off("HotwSplitScreenChanged", De), clearTimeout(ae), clearInterval(qe), T("busy", !1), B.emit("toastrClose", "hotw-character-status");
    }), (x, N) => (b(), _("div", {
      class: "hotw-body hotw-character hotw-editor-layout",
      "aria-busy": c.value || z.value
    }, [
      we((b(), _("div", Go, [
        n("h3", Jo, [
          i(I, { name: "character" }),
          n("span", null, s(e(a)("Characters")), 1)
        ]),
        n("div", {
          class: "hotw-character-grid",
          role: "group",
          "aria-label": e(a)("Driver character")
        }, [
          (b(!0), _(ta, null, Sa(X.value, (h) => (b(), _("div", {
            key: h.id,
            class: "hotw-character-entry"
          }, [
            we((b(), _("button", {
              type: "button",
              class: fe(["hotw-character-card", { selected: h.id === C.value, "is-focused": h.id === J.value }]),
              "aria-pressed": h.id === C.value,
              onFocus: (Z) => J.value = h.id,
              onBlur: N[0] || (N[0] = (Z) => J.value = null),
              "aria-label": h.name,
              "aria-describedby": e(Zt)(h) ? "hotw-character-author-" + h.id : void 0,
              disabled: c.value || z.value || u.disabled,
              onClick: (Z) => sa(h)
            }, [
              n("div", Qo, [
                n("img", {
                  src: h.thumbnail,
                  alt: h.name,
                  width: "256",
                  height: "256",
                  loading: "lazy",
                  decoding: "async"
                }, null, 8, Zo)
              ]),
              n("span", ei, [
                n("span", ai, s(e(a)(h.name)), 1),
                e(Zt)(h) ? (b(), _("span", {
                  key: 0,
                  id: "hotw-character-author-" + h.id,
                  class: "hotw-character-author"
                }, s(e(a)("by")) + " " + s(e(Zt)(h)), 9, ti)) : le("", !0)
              ])
            ], 42, Xo)), [
              [
                e(fa),
                void 0,
                "ok",
                {
                  asMouse: !0,
                  focusRequired: !0
                }
              ]
            ]),
            n("div", li, [
              O.value[h.id] ? (b(), _("span", {
                key: 0,
                class: "hotw-character-check",
                style: wa(O.value[h.id].style),
                "aria-hidden": H.value.length ? void 0 : !0,
                role: H.value.length ? "img" : void 0,
                title: O.value[h.id].label,
                "aria-label": O.value[h.id].label
              }, [
                i(I, { name: "check" })
              ], 12, ni)) : le("", !0),
              i(al, {
                class: "hotw-passenger-choice",
                "model-value": !!be.value.allowed[h.id],
                label: e(a)("Allow {name} as passenger", { name: h.name }),
                disabled: c.value || z.value || u.disabled,
                "onUpdate:modelValue": (Z) => Ke(h)
              }, null, 8, ["model-value", "label", "disabled", "onUpdate:modelValue"])
            ])
          ]))), 128)),
          q.value && ee.value ? we((b(), _("button", {
            key: 0,
            type: "button",
            class: "hotw-character-card hotw-character-download",
            disabled: c.value || z.value || u.disabled,
            onClick: N[1] || (N[1] = (h) => ze())
          }, [
            n("span", ii, [
              i(I, { name: "download" })
            ]),
            n("span", si, [
              n("span", ui, s(e(a)("Download more characters")), 1)
            ])
          ], 8, oi)), [
            [
              e(fa),
              void 0,
              "ok",
              {
                asMouse: !0,
                focusRequired: !0
              }
            ]
          ]) : q.value ? (b(), _("div", ri, [
            n("span", di, [
              i(I, { name: "download" })
            ]),
            n("span", ci, [
              n("span", vi, s(e(a)("HOTW Hub addon required")), 1),
              n("span", hi, s(e(a)("Download and install the addon to get more characters.")), 1)
            ])
          ])) : le("", !0),
          (b(!0), _(ta, null, Sa(R.value, (h) => (b(), _("div", {
            key: "empty-" + h,
            class: "hotw-character-placeholder",
            "aria-hidden": "true"
          }, [...N[7] || (N[7] = [
            n("div", { class: "hotw-character-image" }, null, -1),
            n("div", { class: "hotw-character-details" }, null, -1)
          ])]))), 128))
        ], 8, Yo),
        W.value > 1 ? (b(), _("div", {
          key: 0,
          class: "hotw-character-pages",
          role: "group",
          "aria-label": e(a)("Character pages")
        }, [
          i(e(ce), {
            ref_key: "previousPage",
            ref: F,
            accent: e(de).secondary,
            "aria-label": e(a)("Previous character page"),
            disabled: M.value === 1 || c.value || z.value || u.disabled,
            onClick: N[2] || (N[2] = (h) => Me(-1))
          }, {
            default: k(() => [
              i(I, { name: "chevron-left" })
            ]),
            _: 1
          }, 8, ["accent", "aria-label", "disabled"]),
          n("span", bi, s(e(a)("Page {page} of {pages}", { page: M.value, pages: W.value })), 1),
          i(e(ce), {
            ref_key: "nextPage",
            ref: E,
            accent: e(de).secondary,
            "aria-label": e(a)("Next character page"),
            disabled: M.value === W.value || c.value || z.value || u.disabled,
            onClick: N[3] || (N[3] = (h) => Me(1))
          }, {
            default: k(() => [
              i(I, { name: "chevron-right" })
            ]),
            _: 1
          }, 8, ["accent", "aria-label", "disabled"])
        ], 8, fi)) : le("", !0),
        f.value ? (b(), _e(e(ce), {
          key: 1,
          accent: e(de).secondary,
          disabled: c.value,
          onClick: je
        }, {
          default: k(() => [
            U(s(e(a)("Try again")), 1)
          ]),
          _: 1
        }, 8, ["accent", "disabled"])) : le("", !0)
      ])), [
        [e(Da), !!x.$slots.tail]
      ]),
      we((b(), _("div", mi, [
        n("section", {
          class: "hotw-passengers",
          "aria-label": e(a)("Passengers")
        }, [
          n("h3", pi, [
            i(I, { name: "passengers" }),
            n("span", null, s(e(a)("Passengers")), 1)
          ]),
          n("p", wi, s(e(a)("Select a seat to add or remove a passenger. The seat icon on each character controls random selection.")), 1),
          be.value.seats.length ? (b(), _("div", {
            key: 0,
            class: "hotw-seat-map",
            role: "group",
            "aria-label": e(a)("Vehicle seats"),
            style: wa({ "--seat-rows": be.value.rows })
          }, [
            n("div", ki, [
              i(I, {
                name: "car-top",
                class: "hotw-car-outline"
              })
            ]),
            (b(!0), _(ta, null, Sa(be.value.seats, (h) => we((b(), _("button", {
              key: h.id,
              type: "button",
              class: fe(["hotw-seat-button", { "is-occupied": h.enabled, "is-driver": h.driver }]),
              style: wa({ "grid-row": h.row, "grid-column": h.column }),
              "aria-label": h.label + (h.driver ? " — driver" : h.blocked ? " — occupied" : h.enabled ? " — remove passenger" : " — add passenger"),
              "aria-pressed": h.enabled,
              disabled: c.value || z.value || u.disabled || h.driver || !h.available || h.blocked,
              onClick: (Z) => ea(h)
            }, [
              i(I, {
                name: h.driver ? "wheel" : "seat"
              }, null, 8, ["name"]),
              n("span", null, s(e(a)(h.label)), 1),
              h.character ? (b(), _("small", Ci, s(e(a)(h.character)), 1)) : le("", !0)
            ], 14, _i)), [
              [
                e(fa),
                void 0,
                "ok",
                {
                  asMouse: !0,
                  focusRequired: !0
                }
              ]
            ])), 128))
          ], 12, yi)) : (b(), _("p", Mi, s(e(a)("No passenger seats are available in this vehicle.")), 1)),
          n("div", Si, [
            n("div", {
              class: fe(["hotw-setting hotw-range-row", { "hotw-disabled": u.disabled }]),
              "bng-nav-priority-container": ""
            }, [
              n("div", xi, [
                n("strong", null, [
                  i(I, { name: "seat" }),
                  U(s(e(a)("Front passenger height")), 1)
                ]),
                n("span", null, s(e(a)("Raise or lower passengers in the front seats.")), 1)
              ]),
              n("div", Vi, [
                n("div", $i, [
                  i(xa, {
                    modelValue: Ie.value,
                    "onUpdate:modelValue": N[4] || (N[4] = (h) => Ie.value = h),
                    modelModifiers: { number: !0 },
                    min: "-30",
                    max: "30",
                    step: "1",
                    disabled: u.disabled || c.value || z.value,
                    "aria-label": e(a)("Front passenger height")
                  }, null, 8, ["modelValue", "disabled", "aria-label"]),
                  n("output", null, s(e(a)(Ie.value > 0 ? "+" : "")) + s(e(a)(Ie.value)) + " " + s(e(a)("cm")), 1)
                ]),
                i(e(ce), {
                  accent: e(de).secondary,
                  disabled: u.disabled || c.value || z.value || Math.abs(Ie.value / 100 - (be.value.frontHeight || 0)) < 1e-5,
                  onClick: ia
                }, {
                  default: k(() => [
                    U(s(e(a)("Apply")), 1)
                  ]),
                  _: 1
                }, 8, ["accent", "disabled"])
              ])
            ], 2),
            n("div", {
              class: fe(["hotw-setting hotw-range-row", { "hotw-disabled": u.disabled }]),
              "bng-nav-priority-container": ""
            }, [
              n("div", Bi, [
                n("strong", null, [
                  i(I, { name: "seat" }),
                  U(s(e(a)("Rear passenger height")), 1)
                ]),
                n("span", null, s(e(a)("Raise or lower passengers in the rear seats.")), 1)
              ]),
              n("div", Ei, [
                n("div", Pi, [
                  i(xa, {
                    modelValue: Q.value,
                    "onUpdate:modelValue": N[5] || (N[5] = (h) => Q.value = h),
                    modelModifiers: { number: !0 },
                    min: "-30",
                    max: "30",
                    step: "1",
                    disabled: u.disabled || c.value || z.value,
                    "aria-label": e(a)("Rear passenger height")
                  }, null, 8, ["modelValue", "disabled", "aria-label"]),
                  n("output", null, s(e(a)(Q.value > 0 ? "+" : "")) + s(e(a)(Q.value)) + " " + s(e(a)("cm")), 1)
                ]),
                i(e(ce), {
                  accent: e(de).secondary,
                  disabled: u.disabled || c.value || z.value || Math.abs(Q.value / 100 - (be.value.rearHeight || 0)) < 1e-5,
                  onClick: We
                }, {
                  default: k(() => [
                    U(s(e(a)("Apply")), 1)
                  ]),
                  _: 1
                }, 8, ["accent", "disabled"])
              ])
            ], 2)
          ])
        ], 8, gi),
        rt(x.$slots, "settings"),
        n("section", {
          class: "hotw-character-colors",
          "aria-label": e(a)("Character colors")
        }, [
          n("h3", Hi, [
            i(I, { name: "palette" }),
            n("span", null, s(e(a)("Colors")), 1)
          ]),
          w.value.length ? (b(), _e(Bo, {
            key: 0,
            character: C.value,
            "confirm-reset": u.confirmReset,
            disabled: u.disabled || c.value,
            onBusy: se
          }, null, 8, ["character", "confirm-reset", "disabled"])) : le("", !0)
        ], 8, Ai),
        rt(x.$slots, "tail")
      ])), [
        [
          e(Da),
          !!x.$slots.tail,
          void 0,
          { force: !0 }
        ]
      ]),
      me.value ? (b(), _e(Wo, {
        key: 0,
        info: me.value,
        onClose: N[6] || (N[6] = (h) => me.value = null)
      }, null, 8, ["info"])) : le("", !0)
    ], 8, Ko));
  }
}, Ti = { class: "hotw-support" }, Ii = { class: "hotw-support-row" }, Li = { class: "hotw-support-details" }, Fi = { class: "hotw-support-link" }, Ua = {
  __name: "SupportProject",
  props: { busy: Boolean },
  emits: ["copy"],
  setup(u, { emit: j }) {
    const m = j;
    return (T, B) => (b(), _("div", Ti, [
      n("div", Ii, [
        B[1] || (B[1] = n("img", {
          class: "hotw-coffee-logo",
          src: "/ui/ui-vue/mods/hotw/assets/bmc-logo.png",
          alt: "Buy Me a Coffee",
          width: "512",
          height: "512"
        }, null, -1)),
        n("div", Li, [
          n("strong", null, s(e(a)("Support the project")), 1),
          n("p", null, s(e(a)("If you'd like to support the project and its development, you can buy me a coffee. Thank you!")), 1)
        ])
      ]),
      n("div", Fi, [
        B[2] || (B[2] = n("span", { class: "hotw-support-url" }, "https://buymeacoffee.com/1matzh", -1)),
        i(e(ce), {
          class: "hotw-copy-link",
          accent: e(de).secondary,
          "aria-label": e(a)("Copy the Buy Me a Coffee support link"),
          onClick: B[0] || (B[0] = (w) => m("copy")),
          disabled: u.busy
        }, {
          default: k(() => [
            U(s(e(a)("Copy link")), 1)
          ]),
          _: 1
        }, 8, ["accent", "aria-label", "disabled"])
      ])
    ]));
  }
}, Ni = ["aria-busy"], Ui = { class: "hotw-navigation" }, Oi = { class: "hotw-header" }, Di = ["aria-label"], qi = ["aria-label", "title", "aria-expanded", "disabled"], zi = { class: "hotw-tab-navigation" }, ji = ["aria-label"], Wi = ["data-hotw-tab", "disabled", "aria-selected", "tabindex", "onClick"], Ki = ["aria-label"], Gi = ["aria-pressed", "disabled", "onClick"], Ji = ["aria-label"], Yi = ["aria-current", "aria-label", "onClick"], Xi = ["inert"], Qi = {
  key: 0,
  class: "hotw-empty"
}, Zi = { class: "hotw-options" }, es = { class: "hotw-options" }, as = { class: "hotw-options" }, ts = { class: "hotw-body hotw-editor-layout" }, ls = { class: "hotw-editor-primary" }, ns = {
  key: 0,
  class: "hotw-empty"
}, os = ["data-hotw-icon"], is = { class: "hotw-setting hotw-placement-card" }, ss = { class: "hotw-edit-toggle" }, us = { class: "hotw-grid-wrap" }, rs = { class: "hotw-readout" }, ds = { class: "hotw-editor-options" }, cs = {
  class: "hotw-section-title",
  "data-hotw-section": "setup",
  tabindex: "-1",
  "data-hotw-icon": "settings"
}, vs = { class: "hotw-options" }, hs = ["disabled"], fs = {
  class: "hotw-setting hotw-range-row",
  "bng-nav-priority-container": ""
}, bs = { class: "hotw-setting-copy" }, ms = { class: "hotw-range" }, gs = {
  key: 1,
  class: "hotw-body hotw-editor-layout"
}, ps = { class: "hotw-editor-primary" }, ws = ["data-hotw-icon"], ys = { class: "hotw-setting hotw-placement-card" }, ks = { class: "hotw-edit-toggle" }, _s = { class: "hotw-grid-wrap" }, Cs = { class: "hotw-readout" }, Ms = { class: "hotw-editor-options" }, Ss = {
  class: "hotw-section-title",
  "data-hotw-section": "setup",
  tabindex: "-1",
  "data-hotw-icon": "settings"
}, xs = ["disabled"], Vs = {
  class: "hotw-section-title",
  "data-hotw-section": "posture",
  tabindex: "-1",
  "data-hotw-icon": "posture"
}, $s = ["disabled"], Bs = {
  class: "hotw-setting hotw-range-row",
  "bng-nav-priority-container": ""
}, Es = { class: "hotw-setting-copy" }, Ps = { class: "hotw-bend-controls" }, As = { class: "hotw-range" }, Hs = {
  key: 0,
  class: "hotw-bend-notice",
  role: "status"
}, Rs = { class: "hotw-setting-copy" }, Ts = { class: "hotw-bend-controls" }, Is = { class: "hotw-range" }, Ls = {
  key: 0,
  class: "hotw-bend-notice",
  role: "status"
}, Fs = {
  class: "hotw-section-title",
  "data-hotw-section": "legs",
  tabindex: "-1",
  "data-hotw-icon": "leg-posture"
}, Ns = ["disabled"], Us = {
  class: "hotw-setting hotw-range-row",
  "bng-nav-priority-container": ""
}, Os = { class: "hotw-setting-copy" }, Ds = { class: "hotw-bend-controls" }, qs = { class: "hotw-range" }, zs = {
  key: 0,
  class: "hotw-bend-notice",
  role: "status"
}, js = {
  class: "hotw-section-title",
  "data-hotw-section": "visibility",
  tabindex: "-1",
  "data-hotw-icon": "eye"
}, Ws = { class: "hotw-options" }, Ks = {
  class: "hotw-section-title",
  "data-hotw-section": "animation",
  tabindex: "-1",
  "data-hotw-icon": "animation"
}, Gs = ["aria-label"], Js = { class: "hotw-group-title" }, Ys = { class: "hotw-options" }, Xs = {
  class: "hotw-setting hotw-range-row",
  "bng-nav-priority-container": ""
}, Qs = { class: "hotw-setting-copy" }, Zs = { class: "hotw-option-controls hotw-range-target" }, eu = { class: "hotw-range" }, au = {
  class: "hotw-setting hotw-camera-options",
  "bng-nav-priority-container": ""
}, tu = { class: "hotw-setting-copy" }, lu = { class: "hotw-camera-controls" }, nu = ["aria-label"], ou = {
  key: 0,
  class: "hotw-camera-empty"
}, iu = ["aria-label"], su = { class: "hotw-group-title" }, uu = { class: "hotw-options" }, ru = {
  key: 3,
  class: "hotw-body"
}, du = {
  class: "hotw-section-title",
  "data-hotw-section": "general",
  tabindex: "-1",
  "data-hotw-icon": "general"
}, cu = { class: "hotw-options" }, vu = {
  class: "hotw-section-title",
  "data-hotw-section": "configurations",
  tabindex: "-1",
  "data-hotw-icon": "configurations"
}, hu = ["aria-label"], fu = {
  key: 0,
  class: "hotw-saved-wheel hotw-config-card",
  role: "status"
}, bu = {
  key: 1,
  class: "hotw-saved-wheel hotw-config-card",
  role: "status"
}, mu = {
  key: 2,
  class: "hotw-saved-wheel hotw-saved-pedal hotw-config-card",
  role: "status"
}, gu = {
  class: "hotw-section-title",
  "data-hotw-section": "overlay",
  tabindex: "-1",
  "data-hotw-icon": "layers"
}, pu = { class: "hotw-options" }, wu = ["aria-label"], yu = {
  key: 1,
  class: "hotw-actions"
}, ku = { class: "hotw-footer" }, _u = {
  __name: "CalibrationMain",
  props: { closeMenu: Function },
  setup(u) {
    const j = sn(), m = K(() => [{ value: "auto", label: a("Automatic") }, ...j.value.languages]), T = d({ visibility: { head: !0, upperBody: !0, lowerBody: !0, hands: !0, arms: !0 }, animation: { eyes: !0, headPhysics: !0, headStraight: !0, headMovement: !0, headTilt: !0 } }), B = d(!1), w = d(null);
    function y(l) {
      l.links && !B.value && (T.value = l.links);
    }
    async function c(l, t) {
      if (B.value) return;
      const [o, $] = l.split("."), ie = T.value[o][$];
      T.value[o][$] = t, B.value = !0, w.value = l;
      try {
        const pe = oa(await Qe("setPassengerOptionLink", o, $, t));
        G || (T.value = pe.links);
      } catch (pe) {
        G || (T.value[o][$] = ie), Te(pe);
      } finally {
        B.value = !1, w.value = null;
      }
    }
    const f = qa({ props: { icon: String, title: String, description: String, boldDescription: Boolean, switchRow: Boolean, disabled: Boolean, passenger: String }, setup(l, { slots: t }) {
      return () => {
        var ie, pe, Ya;
        const o = a(l.description), $ = (ie = l.passenger) == null ? void 0 : ie.split(".");
        return Oe("div", { class: ["hotw-setting", l.switchRow && "hotw-setting-switch", l.disabled && "hotw-disabled", $ && "hotw-setting-passenger"], "aria-disabled": l.disabled || void 0, "bng-nav-priority-container": "" }, [
          Oe("div", { class: "hotw-setting-copy" }, [Oe("strong", {}, [Oe(I, { name: l.icon }), a(l.title)]), Oe("span", {}, l.boldDescription ? Oe("b", o) : o)]),
          $ ? Oe("div", { class: "hotw-option-controls" }, [(pe = t.default) == null ? void 0 : pe.call(t), Oe(al, { modelValue: T.value[$[0]][$[1]], label: a("Apply {option} to passengers", { option: a(l.title) }), disabled: l.disabled || !P.value[$[0]][$[1]], busy: w.value === l.passenger, "onUpdate:modelValue": (it) => c(l.passenger, it) })]) : (Ya = t.default) == null ? void 0 : Ya.call(t)
        ]);
      };
    } }), { api: H, events: p } = dt(), C = d({ modes: [] }), O = d(!1), ee = d(!1);
    let M = 0;
    async function F() {
      if (Y.value !== "character" || O.value) return;
      const l = ge.value, t = ++M;
      try {
        const o = await $a(l, "getFirstPersonCameras");
        !G && t === M && ge.value === l && (o != null && o.success) && (o.modes = Array.isArray(o.modes) ? o.modes : [], JSON.stringify(o) !== JSON.stringify(C.value) && (C.value = o));
      } catch {
      }
    }
    async function E(l, t) {
      if (O.value) return;
      const o = ge.value;
      ++M, O.value = !0;
      try {
        const $ = oa(await $a(o, "changeFirstPersonCamera", l, t));
        $.modes = Array.isArray($.modes) ? $.modes : [], !G && ge.value === o && (C.value = $);
      } catch ($) {
        Te($);
      } finally {
        O.value = !1, G || F();
      }
    }
    const W = d(!1);
    async function X() {
      if (!W.value) {
        W.value = !0;
        try {
          oa(await Qe("copySupportLink"));
        } catch (l) {
          Te(l);
        } finally {
          G || (W.value = !1);
        }
      }
    }
    const q = { label: (l) => l.label, value: (l) => l.value }, D = d("wheel"), R = d(!1), J = d(!1), oe = d(!1), z = d(null), be = d(null), Ie = d(!1), Q = d(null), re = d(null), S = d(!1), ne = d(null), ae = d(null), qe = {
      lever: { editor: z, busy: oe, status: be, reset: "Reset gear lever" },
      handbrake: { editor: Q, busy: Ie, status: re, reset: "Reset handbrake" },
      horn: { editor: ne, busy: S, status: ae, reset: "Reset horn" }
    }, Be = K(() => Object.values(qe).some((l) => l.busy.value)), Ye = K(() => [
      { label: "Gear lever", icon: "shifter", status: be.value, missing: "No gear lever found in this vehicle." },
      { label: "Handbrake", icon: "handbrake", status: re.value, missing: "No handbrake lever found in this vehicle." }
    ].map(({ label: l, icon: t, status: o, missing: $ }) => {
      const ie = (o == null ? void 0 : o.available) && o.hasSavedConfiguration, pe = (o == null ? void 0 : o.available) && o.hasDefaultConfiguration;
      return {
        label: l,
        icon: t,
        configured: ie || pe,
        badge: ie ? "Saved" : pe ? "Included" : o != null && o.available ? "Not configured" : "Not found",
        message: ie ? "Saved configuration for this item." : pe ? "Configuration included with the mod." : o != null && o.available ? "No saved configuration." : $
      };
    })), me = [{ label: "Steering wheel", value: "wheel" }, { label: "Gear lever", value: "lever" }, { label: "Handbrake", value: "handbrake" }, { label: "Horn", value: "horn" }], He = qa({ setup() {
      return () => Oe(f, { class: "hotw-placement-target", icon: D.value === "lever" ? "shifter" : D.value, title: "Editing target", description: "Choose the steering wheel, gear lever, handbrake or horn." }, { default: () => Oe(Ba, { modelValue: D.value, options: me, config: q, disabled: te.value || Be.value, "aria-label": a("Hand placement target"), "onUpdate:modelValue": ql }) });
    } }), Ce = [{ label: "Body", value: "arms", icon: "body" }, { label: "Hands", value: "hands", icon: "hand" }, { label: "Feet", value: "feet", icon: "feet" }, { label: "Character", value: "character", icon: "character" }, { label: "Settings", value: "debug", icon: "settings" }], Ee = d(!1), Ze = d(!1), Fe = d(!1), Me = d({}), ze = d(null), Se = d(!1);
    let se = null;
    async function De(l) {
      if (G || Se.value) return !1;
      Se.value = !0;
      try {
        return se = rn(a("Reset {target}?", { target: a(l) }), a("Reset {target} to the default settings? Your current adjustments will be replaced.", { target: a(l) }), Al({ confirmLabel: a("Reset"), cancelLabel: a("Cancel"), destructive: !0, outsideCancel: !1 }), "", !1), await se === !0;
      } catch (t) {
        return G || Te(t), !1;
      } finally {
        se = null, Se.value = !1;
      }
    }
    ha(() => se == null ? void 0 : se.close(!1));
    function xe() {
      Pa("Save or cancel your changes before leaving editing mode.", "warning");
    }
    function je(l) {
      var t, o;
      (o = (t = l.target) == null ? void 0 : t.closest) != null && o.call(t, ".toast-item") || !Se.value && aa.value && et() && !Ra.value.contains(l.target) && (l.preventDefault(), l.stopImmediatePropagation(), xe());
    }
    const Re = d(!1), Xe = d(null);
    async function Ne() {
      const l = ge.value;
      try {
        const t = oa(await Qe("getPedalSettings"));
        !G && l === ge.value && (Xe.value = t.available ? t : null);
      } catch (t) {
        Te(t);
      }
    }
    const ia = [{ label: "Left hand", value: "L" }, { label: "Right hand", value: "R" }], We = [{ label: "Move", value: "position" }, { label: "Rotate", value: "rotation" }], ea = () => ({ L: { position: [0, 0, 0], rotation: [0, 0, 0], closure: 0 }, R: { position: [0, 0, 0], rotation: [0, 0, 0], closure: 0 }, arms: { position: [0, 0, 0], rotation: [0, 0, 0], natural: !0, bend: 0.08, elbowWidth: 0, legExtension: 0 } }), Ke = () => ({ general: { enabled: !0, limitLimbStretch: !1, language: "auto" }, visibility: { hands: !0, arms: !0, body: !0, upperBody: !0, lowerBody: !0, head: !0 }, animation: { eyes: !0, headPhysics: !0, headMovement: !1, headView: !0, cameraAtHead: !0, headStraight: !0, headTilt: 0, steering: !0, pedals: !0, shifting: !0, handbrake: !0, horn: !0, relaxed: !1 }, debug: { enabled: !1, values: !0, targets: !0, skeleton: !0, wheel: !1 } }), sa = (l) => JSON.parse(JSON.stringify(l));
    function x(l) {
      !V.value || te.value || (Z.value[Ge.value].closure = Math.max(-1, Math.min(1, Number(l) / 100)), Ga());
    }
    function N(l) {
      var o, $;
      const t = ea();
      for (const ie of ["L", "R"]) for (const pe of ["position", "rotation"]) (o = l == null ? void 0 : l[ie]) != null && o[pe] && (t[ie][pe] = [...l[ie][pe]]);
      for (const ie of ["L", "R"]) t[ie].closure = Number((($ = l == null ? void 0 : l[ie]) == null ? void 0 : $.closure) ?? 0);
      if (l != null && l.arms) {
        for (const ie of ["position", "rotation"]) l.arms[ie] && (t.arms[ie] = [...l.arms[ie]]);
        t.arms.natural = l.arms.natural !== !1, t.arms.bend = Number(l.arms.bend ?? 0.08), t.arms.elbowWidth = Number(l.arms.elbowWidth ?? 0), t.arms.legExtension = Number(l.arms.legExtension ?? 0);
      }
      return t;
    }
    const h = d({ available: !1 }), Z = d(ea()), V = d(null), la = d(""), P = d(Ke()), Y = d("arms"), Ge = d("L"), v = d("position"), A = d(!1), ue = d("position"), Pe = d(!1), Ae = d(null), Ha = d(null), Ra = d(null), Ta = d(null), Mt = d(null), ya = d(!1), r = d(0), g = d(0), L = d(null), Le = d(0), ye = K(() => ya.value && r.value >= 680 && g.value >= 550), ke = K(() => ye.value && Y.value !== "debug" && (Y.value !== "arms" || h.value.available));
    let ga;
    pa(() => {
      ga = new ResizeObserver((l) => {
        for (const t of l)
          t.target === L.value ? Le.value = t.borderBoxSize[0].blockSize : (r.value = t.contentRect.width, g.value = t.contentRect.height);
      }), ga.observe(Ra.value), ga.observe(L.value, { box: "border-box" });
    }), ha(() => ga == null ? void 0 : ga.disconnect());
    const ba = K(() => Y.value === "hands" ? qe[D.value] : void 0), Ia = K(() => {
      var l, t;
      return D.value === "wheel" ? V.value ?? 0 : ((t = (l = ba.value) == null ? void 0 : l.editor.value) == null ? void 0 : t.session) ?? 0;
    }), Va = K(() => Y.value === "hands" && (!!V.value || Object.keys(Me.value).length > 0 || Object.values(qe).some((l) => {
      var t;
      return (t = l.editor.value) == null ? void 0 : t.session;
    }))), aa = K(() => !!V.value || Va.value || Ze.value), ll = K(() => {
      var l;
      return ba.value ? !!((l = ba.value.editor.value) != null && l.session) : !!(V.value && h.value.available);
    }), Il = K(() => ba.value ? a(ba.value.reset) : `${a("Reset")} ${a(Y.value === "arms" ? "body" : "hands")}`);
    Je([aa, Se], wt);
    const { isControllerUsed: St } = Pl();
    Xt("hotwController", St);
    const ct = d([]), ge = d(0), Xa = d(!1);
    function Ll(l) {
      return /^#[0-9a-f]{6}$/i.test(l.color || "") ? l.color : "var(--accent)";
    }
    Xt("hotwMenuPlayer", ge), Xt("hotwMenuRequest", () => {
      const l = ge.value;
      return (t, ...o) => $a(l, t, ...o);
    });
    const Ft = { subtab_l: !1, subtab_r: !1 }, nl = un();
    function Fl(l) {
      var $, ie, pe;
      const t = ($ = l.detail) == null ? void 0 : $.name;
      if (!["tab_l", "tab_r", "subtab_l", "subtab_r"].includes(t) || !et()) return;
      if (l.preventDefault(), l.stopPropagation(), t.startsWith("subtab_")) {
        ol(l);
        return;
      }
      if (aa.value) {
        l.detail.value && xe();
        return;
      }
      const o = (ie = Ra.value) == null ? void 0 : ie.parentElement;
      o && o.dispatchEvent(new CustomEvent(l.type, { bubbles: !0, cancelable: !0, detail: { ...l.detail, targetScope: (pe = nl.getScopeForElement()) == null ? void 0 : pe.scopeId } }));
    }
    function ol(l) {
      const { name: t, value: o } = l.detail, $ = Number(o) || 0;
      if ($ < 0.15 && (Ft[t] = !1), !et()) return !0;
      if ($ >= 0.5 && !Ft[t]) {
        Ft[t] = !0;
        const ie = t === "subtab_l" ? -1 : 1;
        Se.value || (aa.value ? Pt(ie) : nl.activateScope().then(() => {
          !G && !Se.value && et() && Pt(ie);
        }));
      }
      return !1;
    }
    function Nl() {
      var l, t;
      return aa.value ? (xe(), (t = (l = ze.value) == null ? void 0 : l.querySelector("button")) == null || t.focus(), !1) : !0;
    }
    const Nt = K(() => Y.value === "arms" ? Ha.value : Ae.value), La = d("general");
    let xt = null;
    function vt() {
      xt = null;
    }
    const ht = d([]);
    let ft = null, bt = null;
    function Vt() {
      var t;
      const l = mt().map((o) => ({ id: o.dataset.hotwSection, label: (o.querySelector(":scope > span:not(.hotw-icon)") || o).textContent.trim(), icon: o.dataset.hotwIcon || "move" }));
      JSON.stringify(l) !== JSON.stringify(ht.value) && (ht.value = l), l.some((o) => o.id === La.value) || (La.value = ((t = l[0]) == null ? void 0 : t.id) || "");
    }
    function Ul() {
      bt === null && (bt = requestAnimationFrame(() => {
        bt = null, Vt();
      }));
    }
    function mt() {
      var l;
      return [...((l = Ta.value) == null ? void 0 : l.querySelectorAll("h3[data-hotw-section]")) || []].filter((t) => t.getClientRects().length > 0);
    }
    function $t() {
      var l;
      return ke.value ? [...((l = Ta.value) == null ? void 0 : l.querySelectorAll(".hotw-editor-options")) || []].find((t) => t.getClientRects().length) : Ta.value;
    }
    function Ut(l) {
      const t = $t();
      if (!t || l && l.target !== t) return;
      if (xt) {
        La.value = xt;
        return;
      }
      const o = mt().filter((pe) => t.contains(pe));
      if (!o.length) return;
      const $ = t.getBoundingClientRect().top + 16;
      let ie = o[0];
      for (const pe of o) pe.getBoundingClientRect().top <= $ && (ie = pe);
      t.scrollHeight - t.scrollTop - t.clientHeight < 2 && t.scrollTop > 0 && (ie = o[o.length - 1]), La.value = ie.dataset.hotwSection;
    }
    function Ol(l) {
      const t = mt().find(($) => $.dataset.hotwSection === l);
      if (!t) return;
      const o = ke.value ? t.closest(".hotw-editor-options,.hotw-character-list") : Ta.value;
      xt = l, o && o.scrollTo({ top: o.scrollTop + t.getBoundingClientRect().top - o.getBoundingClientRect().top - 8, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }), t.focus({ preventScroll: !0 }), La.value = l;
    }
    const za = d(0.08), na = d(!1), Qa = d(0), ua = d(!1), Za = d(0), ra = d(!1), Ve = d(!1), ve = d(!1), Bt = d(!1), gt = d(!1), te = K(() => Xa.value || Se.value || ve.value || gt.value || R.value || J.value || Ve.value || Fe.value), ja = K(() => {
      var l;
      return te.value || Y.value === "feet" && Re.value || Y.value === "character" && Ee.value || !!((l = ba.value) != null && l.busy.value);
    });
    function Et() {
      return ja.value;
    }
    function Ot(l, t = !1) {
      if (!(G || Et() || !Ce.some((o) => o.value === l))) {
        if (l !== Y.value && aa.value) {
          xe();
          return;
        }
        Y.value = l, t && Ma(() => {
          var o, $;
          return ($ = (o = Mt.value) == null ? void 0 : o.querySelector('[data-hotw-tab="' + l + '"]')) == null ? void 0 : $.focus();
        });
      }
    }
    function Pt(l) {
      const t = Ce.filter(($) => !Et($.value));
      if (!t.length) return;
      const o = t.findIndex(($) => $.value === Y.value);
      Ot(t[(o + l + t.length) % t.length].value, !0);
    }
    let il = null, pt = null;
    function Dt(l) {
      var t;
      return !!((t = l == null ? void 0 : l.closest) != null && t.call(l, 'textarea,select,[contenteditable]:not([contenteditable="false"]),input:not([type="range"]):not([type="checkbox"]):not([type="radio"]):not([type="button"]):not([type="submit"])'));
    }
    function et() {
      const l = Ra.value;
      return !G && !!(l != null && l.getClientRects().length) && window.getComputedStyle(l).visibility !== "hidden" && !document.querySelector(".hotw-hub-dialog[open]");
    }
    function sl(l, t) {
      if (!et() || Dt(document.activeElement)) return;
      const o = performance.now();
      pt && pt.source !== t && pt.direction === l && o - pt.at < 150 || (pt = { direction: l, source: t, at: o }, Pt(l));
    }
    function ul(l) {
      (l === -1 || l === 1) && sl(l, "native");
    }
    function wt() {
      const l = et();
      Qe("setTabInput", l && !Se.value && !Dt(document.activeElement), l && aa.value).catch(Te);
    }
    function rl(l) {
      var ie;
      if (G || Se.value || l.defaultPrevented || l.isComposing || l.repeat || l.ctrlKey || l.altKey || l.metaKey) return;
      const t = (ie = l.key) == null ? void 0 : ie.toLowerCase(), o = Ra.value;
      if (!["q", "e"].includes(t) || !(o != null && o.getClientRects().length) || window.getComputedStyle(o).visibility === "hidden") return;
      const $ = l.target || document.activeElement;
      Dt($) || (l.preventDefault(), l.stopPropagation(), sl(t === "e" ? 1 : -1, "dom"));
    }
    function Dl(l) {
      if (!(l.defaultPrevented || l.isComposing || l.ctrlKey || l.altKey || l.metaKey || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(l.key)))
        if (l.preventDefault(), l.stopPropagation(), l.key === "ArrowLeft" || l.key === "ArrowRight") Pt(l.key === "ArrowRight" ? 1 : -1);
        else {
          const t = Ce.filter((o) => !Et(o.value));
          t.length && Ot(t[l.key === "Home" ? 0 : t.length - 1].value, !0);
        }
    }
    const Fa = K(() => Y.value === "arms" ? "arms" : "hands"), Ue = K(() => Fa.value === "arms" ? ue.value : v.value), qt = K(() => Fa.value === "arms" ? Pe.value : A.value), da = K(() => Ue.value === "rotation" ? [2, 0, 1] : [0, 2, 1]), Na = K(() => Ue.value === "rotation" ? [-1, -1, -1] : [-1, 1, -1]), Ea = K(() => Ue.value === "position" ? Fa.value === "arms" ? 0.5 : 0.25 : 180), zt = K(() => (Ue.value === "position" ? 5e-3 : 2) * (qt.value ? 0.2 : 1)), ca = K(() => Fa.value === "arms" ? Z.value.arms[Ue.value] : Z.value[Ge.value][Ue.value]), dl = K(() => ({ left: 50 + ca.value[da.value[0]] / Ea.value * 46 * Na.value[0] + "%", top: 50 - ca.value[da.value[1]] / Ea.value * 46 * Na.value[1] + "%" })), at = (l) => (l >= 0 ? "+" : "") + (l * (Ue.value === "position" ? 100 : 1)).toFixed(Ue.value === "position" ? 1 : 0) + (Ue.value === "position" ? " cm" : "°");
    let G = !1, va = null, cl = null, ka = null, _a = null, vl = 0, Wa = null, tt = null, jt = 0;
    function $a(l, t, ...o) {
      const $ = l !== 0, ie = JSON.stringify($ ? [l, t, ...o] : o);
      let pe = "=";
      for (; ie.includes("]" + pe + "]"); ) pe += "=";
      const Ya = $ ? "menuCommand" : t;
      return new Promise((it, Rt) => {
        try {
          H.engineLua("(function() local a=jsonDecode([" + pe + "[" + ie + "]" + pe + "]); return extensions.hotw." + Ya + "(unpack(a)) end)()", it);
        } catch (ma) {
          Rt(ma);
        }
      });
    }
    function Qe(l, ...t) {
      return $a(ge.value, l, ...t);
    }
    let hl = 0;
    async function Wt() {
      var t;
      const l = ++hl;
      try {
        const o = await $a(0, "getMenuPlayers");
        if (G || l !== hl) return;
        ct.value = Array.isArray(o) ? o : [], ct.value.some(($) => $.player === ge.value) || await fl(((t = ct.value[0]) == null ? void 0 : t.player) ?? 0, !0);
      } catch (o) {
        Te(o);
      }
    }
    async function fl(l, t = !1) {
      if (G || ge.value === l || !t && (aa.value || ja.value)) return;
      Xa.value = !0;
      const o = ge.value;
      try {
        if (tt !== null && kl(), await Gt, G || ge.value !== o) return;
        const $ = V.value;
        $ && $a(o, "closeHandEditor", $, !1).catch(() => {
        }), Kt(o), V.value = null, Ze.value = !1, na.value = !1, ua.value = !1, ra.value = !1, h.value = { available: !1 }, Z.value = ea(), Xe.value = null, be.value = null, re.value = null, ae.value = null, ge.value = l, await Promise.all([At(), pl(), Y.value === "debug" ? Ne() : null]);
      } finally {
        G || (Xa.value = !1);
      }
    }
    function oa(l) {
      if (!l || l.success === !1) throw Error((l == null ? void 0 : l.message) || "Please try again.");
      return l;
    }
    function Ka(l) {
      oa(l), !G && (h.value = l, l.values && (Z.value = N(l.values), na.value || (za.value = Z.value.arms.bend), ua.value || (Qa.value = Z.value.arms.elbowWidth), ra.value || (Za.value = Z.value.arms.legExtension)), la.value = l.message || "");
    }
    function Pa(l, t = "info", o = !1) {
      G || p.emit("toastrMsg", { label: "hotw-editor-status", type: t, title: "Hands on the Wheel: " + a({ success: "Success", warning: "Warning", info: "Status", error: "Error" }[t] || "Status"), msg: a(l), config: { timeOut: o ? 0 : t === "error" ? 1e4 : 3e3, closeButton: !0 } });
    }
    function Te(l) {
      G || (jt++, la.value = l.message || String(l), Pa(la.value, "error"));
    }
    async function bl(l = "Loading, please wait...") {
      ve.value = !0, Pa(l, "info", !0), await Ma(), await new Promise((t) => requestAnimationFrame(() => requestAnimationFrame(t)));
    }
    async function ml() {
      if (!(G || ve.value)) {
        ve.value = !0;
        try {
          if (G) return;
          const l = oa(await Qe("openHandEditor", Fa.value));
          if (G) {
            l.session && await Qe("closeHandEditor", l.session, !1);
            return;
          }
          if (!l.session) throw Error(l.message || "Could not start editing.");
          na.value = !1, ua.value = !1, ra.value = !1, Ka(l), V.value = l.session, Pa("Editing mode is ready."), V.value && Fa.value === "hands" && (Ge.value !== "L" || v.value !== "position") && Ga("hands");
        } catch (l) {
          Te(l);
        } finally {
          G || (ve.value = !1);
        }
      }
    }
    function yt(l) {
      P.value.general.enabled && (Me.value[l] = !0);
    }
    function Kt(l) {
      for (const t of Object.keys(Me.value)) $a(l, "finishTargetOnly", t, !1).catch(() => {
      });
      Me.value = {};
    }
    function gl(l) {
      l ? Y.value === "hands" && !h.value.available ? yt("wheel") : ml() : aa.value && xe();
    }
    async function ql(l) {
      var Ya, it, Rt;
      if (l === D.value || te.value || Be.value) return;
      const t = Va.value, o = $t(), $ = mt().find((ma) => ma.dataset.hotwSection === "setup"), ie = o && $ ? $.getBoundingClientRect().top - o.getBoundingClientRect().top : null, pe = (o == null ? void 0 : o.scrollTop) || 0;
      R.value = !0;
      try {
        await lt();
        for (const [st, Ca] of Object.entries(qe)) (Ya = Ca.editor.value) != null && Ya.session && await Ca.editor.value.setActive(st === l);
        D.value = l, await Ma(), await new Promise((st) => requestAnimationFrame(() => requestAnimationFrame(st)));
        const ma = qe[l];
        t && (ma ? (it = ma.status.value) != null && it.available && !((Rt = ma.editor.value) != null && Rt.session) && await ma.editor.value.open() : !V.value && h.value.available && await ml());
      } catch (ma) {
        Te(ma);
      } finally {
        await Ma();
        const ma = mt().find((Ca) => Ca.dataset.hotwSection === "setup"), st = () => {
          const Ca = $t();
          Ca && (Ca.scrollTo({ top: ma && ie !== null ? Ca.scrollTop + ma.getBoundingClientRect().top - Ca.getBoundingClientRect().top - ie : pe, behavior: "auto" }), Ut());
        };
        st(), await new Promise((Ca) => requestAnimationFrame(Ca)), st(), R.value = !1;
      }
    }
    async function At() {
      const l = ge.value;
      try {
        const t = await Qe("getWheelSettings");
        l === ge.value && Ka(t);
      } catch (t) {
        l === ge.value && Te(t);
      }
    }
    async function pl() {
      const l = ge.value;
      try {
        const t = oa(await Qe("getInterfaceSettings"));
        !G && l === ge.value && (Qt(t.localization), P.value = { general: { ...Ke().general, ...t.general }, visibility: { ...Ke().visibility, ...t.visibility }, animation: { ...Ke().animation, ...t.animation }, debug: { ...Ke().debug, ...t.debug } });
      } catch (t) {
        Te(t);
      }
    }
    async function wl() {
      if (!(G || P.value.general.language !== "auto"))
        try {
          const l = oa(await Qe("getInterfaceSettings"));
          !G && P.value.general.language === "auto" && Qt(l.localization);
        } catch (l) {
          Te(l);
        }
    }
    let Gt = Promise.resolve();
    function yl(l, t) {
      if (aa.value) {
        xe();
        return;
      }
      P.value.general[l] = t, $e();
    }
    function kl() {
      clearTimeout(tt), tt = null;
      const l = ge.value, t = sa(P.value);
      Gt = Gt.then(async () => {
        var $;
        const o = oa(await $a(l, "applyInterfaceSettings", t));
        !G && l === ge.value && (($ = o.general) == null ? void 0 : $.language) === P.value.general.language && Qt(o.localization);
      }).catch(Te);
    }
    function $e() {
      clearTimeout(tt), tt = setTimeout(kl, 0);
    }
    async function Ht(l, t) {
      if (!(G || te.value))
        try {
          if (ve.value = !0, await lt(), G) return;
          const o = h.value.key + "|" + h.value.vehicleKey + "|" + h.value.vehicleId, $ = oa(await Qe("applyBodyPosture", o, l, t));
          l === "elbowWidth" && (ua.value = !1), l === "legExtension" && (ra.value = !1), l === "bend" && (na.value = !1), Ka($), Pa("Posture applied.", V.value ? "info" : "success");
        } catch (o) {
          Te(o), V.value || await At();
        } finally {
          G || (ve.value = !1);
        }
    }
    function zl() {
      Promise.resolve().then(() => {
        Z.value.arms.natural || (na.value = !1, za.value = Z.value.arms.bend), Ht("natural", Z.value.arms.natural);
      });
    }
    async function jl(l) {
      if (G || te.value || !V.value) return;
      const t = jt;
      try {
        if (ve.value = !0, G) return;
        Ga(l), await lt(), t === jt && Pa("Preview is ready.");
      } catch (o) {
        Te(o);
      } finally {
        G || (ve.value = !1);
      }
    }
    function Wl(l) {
      G || te.value || !Z.value.arms.natural || (za.value = Ja(Number(l.target.value), 0.25), na.value = Math.abs(za.value - Z.value.arms.bend) > 1e-6);
    }
    function Kl(l) {
      G || te.value || (Qa.value = Ja(Number(l.target.value), 0.25), ua.value = Math.abs(Qa.value - Z.value.arms.elbowWidth) > 1e-6);
    }
    function Gl(l) {
      G || te.value || (Za.value = Math.max(0, Math.min(1, Number(l.target.value))), ra.value = Math.abs(Za.value - Z.value.arms.legExtension) > 1e-6);
    }
    async function Jl() {
      ra.value && await Ht("legExtension", Za.value);
    }
    async function Yl() {
      ua.value && await Ht("elbowWidth", Qa.value);
    }
    async function Xl() {
      na.value && Z.value.arms.natural && await Ht("bend", za.value);
    }
    function _l() {
      va !== null || G || (va = requestAnimationFrame(() => {
        va = null, Jt();
      }));
    }
    function Ga(l = Fa.value) {
      G || !V.value || (ka = { scope: l, id: V.value, values: sa(Z.value), side: Ge.value, mode: v.value, revision: ++vl }, h.value = { ...h.value, origin: "Unsaved changes", dirty: !0 }, la.value = "", _l());
    }
    function Jt() {
      if (G || _a || !ka) return;
      const l = ka;
      ka = null, Bt.value = !0;
      const o = (async () => {
        if (G) return;
        const $ = oa(await (l.scope === "arms" ? Qe("previewArmEditor", l.id, l.values) : Qe("previewHandEditor", l.id, l.values, l.side, l.mode)));
        !G && V.value === l.id && vl === l.revision && Ka($);
      })().catch(Te).finally(() => {
        _a === o && (_a = null), G || (Bt.value = !1, ka && _l());
      });
      _a = o;
    }
    async function lt() {
      for (va !== null && (cancelAnimationFrame(va), va = null), Jt(); _a; )
        await _a, ka && Jt();
      if (ka) return lt();
    }
    function nt() {
      lt().catch(Te);
    }
    const Ja = (l, t) => Math.max(-t, Math.min(t, l));
    function Cl(l) {
      if (G || ve.value || Ve.value || !V.value || l.button !== 0) return;
      l.preventDefault(), Nt.value.focus(), Nt.value.setPointerCapture(l.pointerId);
      const t = Nt.value.getBoundingClientRect();
      Wa = { id: l.pointerId, rect: t, base: [...ca.value], x: l.clientX, y: l.clientY, axes: [...da.value], directions: [...Na.value], scope: Fa.value, side: Ge.value, mode: Ue.value, extent: Ea.value, fine: qt.value }, gt.value = !0, Yt(l);
    }
    function Ql(l) {
      return l.scope === "arms" ? Z.value.arms[l.mode] : Z.value[l.side][l.mode];
    }
    function Yt(l) {
      const t = Wa;
      if (!t || t.id !== l.pointerId) return;
      const o = Ql(t), $ = t.rect.width * 0.46, ie = t.rect.height * 0.46;
      o[t.axes[0]] = Ja(t.fine ? t.base[t.axes[0]] + (l.clientX - t.x) / $ * t.extent * 0.2 * t.directions[0] : (l.clientX - t.rect.left - t.rect.width / 2) / $ * t.extent * t.directions[0], t.extent), o[t.axes[1]] = Ja(t.fine ? t.base[t.axes[1]] - (l.clientY - t.y) / ie * t.extent * 0.2 * t.directions[1] : -(l.clientY - t.rect.top - t.rect.height / 2) / ie * t.extent * t.directions[1], t.extent), Ga(t.scope);
    }
    function ot(l) {
      !Wa || l && l.pointerId !== Wa.id || (Wa = null, gt.value = !1, nt());
    }
    function Ml(l, t) {
      if (G || ve.value || Ve.value || !V.value) return;
      const o = Ea.value * (qt.value ? 0.2 : 1);
      for (const [$, ie] of [[0, l], [1, t]]) ca.value[da.value[$]] = Ja(ca.value[da.value[$]] + ie * o * Na.value[$], Ea.value);
      Ga();
    }
    function Sl(l, t) {
      G || ve.value || Ve.value || !V.value || (ca.value[da.value[l]] = Ja(t * Na.value[l], Ea.value), Ga());
    }
    function xl(l) {
      const t = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [1, 1], ArrowDown: [1, -1] };
      if (!t[l.key] || ve.value || Ve.value || !V.value) return;
      l.preventDefault(), l.stopPropagation();
      const [o, $] = t[l.key];
      ca.value[da.value[o]] = Ja(ca.value[da.value[o]] + $ * zt.value * Na.value[o], Ea.value), Ga();
    }
    async function Vl(l) {
      if (ve.value || !V.value || l && (na.value || ua.value || ra.value)) return;
      const t = V.value;
      try {
        if (await bl(l ? "Saving, please wait..." : "Closing, please wait..."), l ? await lt() : (ka = null, va !== null && (cancelAnimationFrame(va), va = null), _a && await _a.catch(() => {
        })), G) return;
        const o = oa(await Qe("closeHandEditor", t, l));
        na.value = !1, ua.value = !1, ra.value = !1, Ka(o), V.value = null, Pa(l ? "Configuration saved." : "Changes discarded.", l ? "success" : "info");
      } catch (o) {
        Te(o);
      } finally {
        G || (ve.value = !1);
      }
    }
    async function $l(l) {
      if (!(te.value || Be.value)) {
        if (Y.value !== "hands") {
          await Vl(l);
          return;
        }
        if (!(l && (na.value || ua.value || ra.value))) {
          J.value = !0;
          try {
            if (V.value && (await Vl(l), V.value))
              return;
            for (const o of Object.values(qe)) {
              const $ = o.editor.value;
              if ($ != null && $.session && !await $.close(l, !0)) return;
            }
            const t = Object.keys(Me.value);
            for (const o of t)
              oa(await Qe("finishTargetOnly", o, l)), delete Me.value[o];
            l && t.length && (await At(), Pa("Vehicle target saved.", "success"));
          } catch (t) {
            Te(t);
          } finally {
            J.value = !1;
          }
        }
      }
    }
    async function Zl() {
      te.value || Be.value || !ll.value || (ba.value ? await ba.value.editor.value.reset() : await en());
    }
    async function en() {
      if (te.value || !V.value) return;
      const l = V.value, t = Y.value;
      if (!(!await De(t === "arms" ? "body" : "hands") || G || V.value !== l || Y.value !== t)) {
        ve.value = !0, ka = null, va !== null && (cancelAnimationFrame(va), va = null);
        try {
          if (await bl("Resetting, please wait..."), _a && await _a, G) return;
          const o = oa(await Qe(Y.value === "arms" ? "resetArmEditor" : "resetHandEditor", V.value));
          na.value = !1, ua.value = !1, ra.value = !1, Ka(o), Pa("Default settings restored. Save to keep this change.");
        } catch (o) {
          Te(o);
        } finally {
          G || (ve.value = !1);
        }
      }
    }
    return Je([Ge, v], () => {
      V.value && !G && jl("hands");
    }), Je(Y, async (l) => {
      var t, o;
      vt(), l === "debug" && Ne(), await Ma(), Vt(), (t = $t()) == null || t.scrollTo({ top: 0, behavior: "auto" }), La.value = ((o = ht.value[0]) == null ? void 0 : o.id) || "";
    }), Je(D, async () => {
      vt(), await Ma(), Vt(), Ut();
    }), Je([Y, ge], ([, l], [, t]) => {
      l !== t && (C.value = { modes: [] }), F();
    }), pa(() => p.on("onCameraNameChanged", F)), ha(() => p.off("onCameraNameChanged", F)), Je(() => h.value.vehicleId, (l, t) => {
      t != null && l !== t && !J.value && Kt(ge.value);
    }), pa(() => {
      Vt(), ft = new MutationObserver(Ul), ft.observe(Ta.value, { subtree: !0, childList: !0, characterData: !0, attributes: !0, attributeFilter: ["style", "data-hotw-icon"] });
    }), ha(() => {
      ft == null || ft.disconnect(), bt !== null && cancelAnimationFrame(bt);
    }), pa(() => {
      window.addEventListener("keydown", rl, !0), window.addEventListener("click", je, !0), window.addEventListener("focusin", wt), p.on("SettingsChanged", wl), p.on("HotwSplitScreenChanged", Wt), Wt(), p.on("HotwTabInput", ul), p.on("HotwEditorExitBlocked", xe), wt(), il = setInterval(() => {
        wt(), F();
      }, 1e3);
    }), ha(() => {
      window.removeEventListener("keydown", rl, !0), window.removeEventListener("click", je, !0), window.removeEventListener("focusin", wt), p.off("SettingsChanged", wl), p.off("HotwSplitScreenChanged", Wt), p.off("HotwTabInput", ul), p.off("HotwEditorExitBlocked", xe), clearInterval(il), Qe("setTabInput", !1).catch(() => {
      });
    }), pa(() => {
      pl(), At(), cl = setInterval(async () => {
        if (G || ve.value || Xa.value || Bt.value || ka || Wa) return;
        const l = ge.value;
        try {
          Y.value === "debug" && await Ne();
          const t = oa(await $a(l, "getWheelSettings"));
          if (G || l !== ge.value) return;
          if (t.key !== h.value.key || t.vehicleKey !== h.value.vehicleKey || t.vehicleId !== h.value.vehicleId || t.available !== h.value.available) {
            const o = V.value;
            V.value = null, na.value = !1, ua.value = !1, ra.value = !1, Ka(t), o && await Qe("closeHandEditor", o, !1);
          } else
            h.value = { ...h.value, hasSavedConfiguration: !!t.hasSavedConfiguration, hasDefaultConfiguration: !!t.hasDefaultConfiguration, hasSavedBodyConfiguration: !!t.hasSavedBodyConfiguration, hasDefaultBodyConfiguration: !!t.hasDefaultBodyConfiguration };
        } catch (t) {
          Te(t);
        }
      }, 1e3);
    }), ha(() => {
      p.emit("toastrClose", "hotw-editor-status"), G = !0, va !== null && cancelAnimationFrame(va), clearInterval(cl), clearTimeout(tt), ka = null, Wa = null;
      const l = V.value, t = ge.value;
      Kt(t), l && Promise.resolve(_a).catch(() => {
      }).then(() => $a(t, "closeHandEditor", l, !1)).catch(() => {
      });
    }), (l, t) => we((b(), _("section", {
      ref_key: "panel",
      ref: Ra,
      class: fe(["hotw-panel", { "hotw-controller": e(St), "hotw-expanded": ya.value, "hotw-two-columns": ye.value }]),
      onUi_navCapture: Fl,
      "aria-busy": ja.value || Bt.value
    }, [
      n("div", Ui, [
        n("header", Oi, [
          n("h2", null, s(e(a)("Hands on the Wheel")), 1),
          n("span", {
            class: "hotw-version",
            "aria-label": e(a)("Mod version")
          }, "v1.0.3 legacy", 8, Di),
          n("div", { class: "hotw-header-actions" }, [
            we((b(), _("button", {
              type: "button",
              class: "hotw-header-action hotw-expand",
              "aria-label": a(ya.value ? "Collapse menu" : "Expand menu"),
              title: a(ya.value ? "Collapse menu" : "Expand menu"),
              "aria-expanded": ya.value,
              disabled: ja.value,
              onClick: t[0] || (t[0] = () => ya.value = !ya.value)
            }, [i(I, { name: ya.value ? "collapse-panel" : "expand-panel" }, null, 8, ["name"])], 8, qi)), [
              [e(fa), void 0, "ok", { asMouse: true, focusRequired: true }]
            ]),
            u.closeMenu ? we((b(), _("button", {
              type: "button",
              class: "hotw-header-action hotw-close",
              "aria-label": a("Close"),
              title: a("Close"),
              onClick: () => u.closeMenu()
            }, [i(I, { name: "close" })], 8, ["aria-label", "title", "onClick"])), [
              [e(fa), void 0, "ok", { asMouse: true, focusRequired: true }]
            ]) : null
          ]),
          n("p", { class: "hotw-legacy-notice" }, s(a("Experimental support for BeamNG.drive 0.38.4 and earlier. Some features may not work as expected.")), 1)
        ]),
        n("div", zi, [
          n("span", {
            class: fe(["hotw-tab-hint", { "is-disabled": ja.value }]),
            "aria-hidden": "true"
          }, [
            e(St) ? (b(), _e(e(Bl), {
              key: 0,
              "ui-event": "subtab_l",
              controller: ""
            })) : (b(), _e(I, {
              key: 1,
              name: "key-q"
            }))
          ], 2),
          n("nav", {
            ref_key: "tabList",
            ref: Mt,
            class: "hotw-tabs",
            role: "tablist",
            "aria-label": e(a)("Hands on the Wheel settings. Q: previous tab. E: next tab."),
            "aria-keyshortcuts": "Q E",
            onKeydown: Dl
          }, [
            (b(), _(ta, null, Sa(Ce, (o) => we((b(), _("button", {
              key: o.value,
              type: "button",
              role: "tab",
              "data-hotw-tab": o.value,
              disabled: Et(o.value),
              class: fe({ active: Y.value === o.value }),
              "aria-selected": Y.value === o.value,
              tabindex: Y.value === o.value ? 0 : -1,
              onClick: ($) => Ot(o.value)
            }, [
              n("span", null, s(e(a)(o.label)), 1)
            ], 10, Wi)), [
              [
                e(fa),
                void 0,
                "ok",
                {
                  asMouse: !0,
                  focusRequired: !0
                }
              ]
            ])), 64))
          ], 40, ji),
          n("span", {
            class: fe(["hotw-tab-hint", { "is-disabled": ja.value }]),
            "aria-hidden": "true"
          }, [
            e(St) ? (b(), _e(e(Bl), {
              key: 0,
              "ui-event": "subtab_r",
              controller: ""
            })) : (b(), _e(I, {
              key: 1,
              name: "key-e"
            }))
          ], 2)
        ]),
        ct.value.length ? (b(), _("div", {
          key: 0,
          class: "hotw-menu-players",
          role: "group",
          "aria-label": e(a)("Choose a player")
        }, [
          (b(!0), _(ta, null, Sa(ct.value, (o) => we((b(), _("button", {
            key: o.player,
            type: "button",
            "aria-pressed": ge.value === o.player,
            disabled: aa.value || ja.value,
            style: wa({ "--player-color": Ll(o) }),
            onClick: ($) => fl(o.player)
          }, [
            e(Tt)[o.icon] ? (b(), _e(e(Hl), {
              key: 0,
              type: e(Tt)[o.icon],
              "aria-hidden": "true"
            }, null, 8, ["type"])) : (b(), _e(I, {
              key: 1,
              name: "character",
              "aria-hidden": "true"
            })),
            n("span", null, s(o.label || e(a)("Player {number}", { number: o.player + 1 })), 1)
          ], 12, Gi)), [
            [
              e(fa),
              void 0,
              "ok",
              {
                asMouse: !0,
                focusRequired: !0
              }
            ]
          ])), 128))
        ], 8, Ki)) : le("", !0),
        ht.value.length ? (b(), _("nav", {
          key: 1,
          class: "hotw-section-links",
          "aria-label": e(a)("Sections in this tab")
        }, [
          (b(!0), _(ta, null, Sa(ht.value, (o) => we((b(), _("button", {
            key: o.id,
            type: "button",
            "aria-current": La.value === o.id ? "location" : void 0,
            class: fe({ active: La.value === o.id }),
            "aria-label": o.label,
            onClick: ($) => Ol(o.id)
          }, [
            i(I, {
              name: o.icon
            }, null, 8, ["name"])
          ], 10, Yi)), [
            [
              e(fa),
              void 0,
              "ok",
              {
                asMouse: !0,
                focusRequired: !0
              }
            ]
          ])), 128))
        ], 8, Ji)) : le("", !0)
      ]),
      we((b(), _("div", {
        ref_key: "content",
        ref: Ta,
        class: fe(["hotw-scroll", { "hotw-split-content": ke.value }]),
        style: wa(ke.value && Le.value ? { "--hotw-footer-space": `${Le.value + 10}px` } : void 0),
        onScrollCapturePassive: Ut,
        onWheelPassive: vt,
        onPointerdown: vt,
        onKeydown: vt
      }, [
        (b(), _("div", {
          key: ge.value,
          class: "hotw-player-content",
          inert: Xa.value
        }, [
          !h.value.available && Y.value === "arms" ? (b(), _("p", Qi, s(e(a)(la.value || "Enter a vehicle to adjust the driver.")), 1)) : le("", !0),
          we(i(el, {
            ref_key: "leverEditor",
            ref: z,
            "confirm-reset": De,
            disabled: ve.value || Ve.value || J.value || Fe.value,
            "target-only": !!Me.value.lever,
            onEditTarget: t[2] || (t[2] = (o) => yt("lever")),
            onBusy: t[3] || (t[3] = (o) => oe.value = o),
            onStatus: t[4] || (t[4] = (o) => be.value = o)
          }, kt({
            placement: k(() => [
              n("div", Zi, [
                i(e(He))
              ]),
              i(ut, {
                scope: "hands",
                active: Y.value === "hands" && D.value === "lever",
                disabled: te.value || oe.value,
                onBusy: t[1] || (t[1] = (o) => Ve.value = o)
              }, null, 8, ["active", "disabled"])
            ]),
            _: 2
          }, [
            ke.value && Y.value === "hands" && D.value === "lever" ? {
              name: "tail",
              fn: k(() => [
                i(Ua, {
                  busy: W.value,
                  onCopy: X
                }, null, 8, ["busy"])
              ]),
              key: "0"
            } : void 0
          ]), 1032, ["disabled", "target-only"]), [
            [Oa, Y.value === "hands" && D.value === "lever"]
          ]),
          we(i(el, {
            kind: "handbrake",
            ref_key: "handbrakeEditor",
            ref: Q,
            "confirm-reset": De,
            disabled: ve.value || Ve.value || J.value || Fe.value,
            "target-only": !!Me.value.handbrake,
            onEditTarget: t[6] || (t[6] = (o) => yt("handbrake")),
            onBusy: t[7] || (t[7] = (o) => Ie.value = o),
            onStatus: t[8] || (t[8] = (o) => re.value = o)
          }, kt({
            placement: k(() => [
              n("div", es, [
                i(e(He))
              ]),
              i(ut, {
                scope: "hands",
                active: Y.value === "hands" && D.value === "handbrake",
                disabled: te.value || Ie.value,
                onBusy: t[5] || (t[5] = (o) => Ve.value = o)
              }, null, 8, ["active", "disabled"])
            ]),
            _: 2
          }, [
            ke.value && Y.value === "hands" && D.value === "handbrake" ? {
              name: "tail",
              fn: k(() => [
                i(Ua, {
                  busy: W.value,
                  onCopy: X
                }, null, 8, ["busy"])
              ]),
              key: "0"
            } : void 0
          ]), 1032, ["disabled", "target-only"]), [
            [Oa, Y.value === "hands" && D.value === "handbrake"]
          ]),
          we(i(el, {
            kind: "horn",
            ref_key: "hornEditor",
            ref: ne,
            "confirm-reset": De,
            disabled: ve.value || Ve.value || J.value || Fe.value,
            "target-only": !!Me.value.horn,
            onEditTarget: t[10] || (t[10] = (o) => yt("horn")),
            onBusy: t[11] || (t[11] = (o) => S.value = o),
            onStatus: t[12] || (t[12] = (o) => ae.value = o)
          }, kt({
            placement: k(() => [
              n("div", as, [
                i(e(He))
              ]),
              i(ut, {
                scope: "hands",
                active: Y.value === "hands" && D.value === "horn",
                disabled: te.value || S.value,
                onBusy: t[9] || (t[9] = (o) => Ve.value = o)
              }, null, 8, ["active", "disabled"])
            ]),
            _: 2
          }, [
            ke.value && Y.value === "hands" && D.value === "horn" ? {
              name: "tail",
              fn: k(() => [
                i(Ua, {
                  busy: W.value,
                  onCopy: X
                }, null, 8, ["busy"])
              ]),
              key: "0"
            } : void 0
          ]), 1032, ["disabled", "target-only"]), [
            [Oa, Y.value === "hands" && D.value === "horn"]
          ]),
          we(n("div", ts, [
            n("div", ls, [
              h.value.available ? le("", !0) : (b(), _("p", ns, s(e(a)(la.value || "Enter a vehicle to adjust the driver.")), 1)),
              n("h3", {
                class: "hotw-section-title",
                "data-hotw-section": "position",
                tabindex: "-1",
                "data-hotw-icon": Ue.value === "position" ? "move" : "rotate"
              }, [
                i(I, {
                  name: Ue.value === "position" ? "move" : "rotate"
                }, null, 8, ["name"]),
                n("span", null, s(e(a)(Ue.value === "position" ? "Position" : "Rotation")), 1)
              ], 8, os),
              n("div", is, [
                n("div", ss, [
                  i(e(f), {
                    icon: "edit",
                    title: e(a)("Editing mode"),
                    description: e(a)("Turn on to adjust the hand position."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        "model-value": !!(V.value || Me.value.wheel),
                        disabled: te.value || !P.value.general.enabled,
                        "aria-label": e(a)("Enable editing"),
                        "onUpdate:modelValue": gl
                      }, null, 8, ["model-value", "disabled", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"])
                ]),
                n("div", {
                  class: fe(["hotw-setting-copy", { "hotw-disabled": !V.value || ve.value || Ve.value }])
                }, [
                  n("strong", null, s(e(a)("Adjustment")), 1),
                  n("span", null, s(e(a)("Drag the grid in any direction. Use the slider for {axis}.", { axis: e(a)((Ue.value === "position" ? "depth" : "twist") == "depth" ? "Depth" : "Twist") })), 1)
                ], 2),
                n("div", {
                  class: fe(["hotw-editor", { "hotw-disabled": !V.value || ve.value || Ve.value }])
                }, [
                  n("div", us, [
                    i(Ct, {
                      ref_key: "wheelGrid",
                      ref: Ae,
                      class: "hotw-grid",
                      disabled: !V.value || ve.value || Ve.value,
                      onMove: Ml,
                      onFinish: nt,
                      tabindex: !V.value || ve.value || Ve.value ? -1 : 0,
                      "aria-disabled": !V.value || ve.value || Ve.value,
                      role: "group",
                      "aria-label": e(a)("Hand placement grid"),
                      onKeydown: xl,
                      onPointerdown: Cl,
                      onPointermove: Yt,
                      onPointerup: ot,
                      onPointercancel: ot,
                      onLostpointercapture: ot
                    }, {
                      default: k(() => [
                        n("span", {
                          class: "hotw-point",
                          style: wa(dl.value)
                        }, null, 4)
                      ]),
                      _: 1
                    }, 8, ["disabled", "tabindex", "aria-disabled", "aria-label"]),
                    n("div", rs, [
                      n("span", null, [
                        U(s(e(a)("Horizontal")) + " ", 1),
                        n("b", null, s(e(a)(at(ca.value[da.value[0]]))), 1)
                      ]),
                      n("span", null, [
                        U(s(e(a)("Vertical")) + " ", 1),
                        n("b", null, s(e(a)(at(ca.value[da.value[1]]))), 1)
                      ])
                    ])
                  ]),
                  i(It, {
                    vector: ca.value,
                    axes: da.value,
                    directions: Na.value,
                    extent: Ea.value,
                    step: zt.value,
                    rotation: Ue.value === "rotation",
                    disabled: !V.value || ve.value || Ve.value || gt.value,
                    format: at,
                    label: e(a)("Placement"),
                    onAxis: Sl,
                    onChange: nt
                  }, null, 8, ["vector", "axes", "directions", "extent", "step", "rotation", "disabled", "label"])
                ], 2)
              ])
            ]),
            we((b(), _("div", ds, [
              n("h3", cs, [
                i(I, { name: "settings" }),
                n("span", null, s(e(a)("Setup")), 1)
              ]),
              n("div", vs, [
                i(e(He))
              ]),
              i(ut, {
                scope: "hands",
                active: Y.value === "hands" && D.value === "wheel",
                disabled: te.value,
                onBusy: t[13] || (t[13] = (o) => Ve.value = o)
              }, null, 8, ["active", "disabled"]),
              n("fieldset", {
                class: fe(["hotw-options", { "hotw-disabled": te.value || !(V.value || Me.value.wheel) }]),
                disabled: te.value || !(V.value || Me.value.wheel)
              }, [
                i(e(f), {
                  icon: "hand",
                  title: e(a)("Editing hand"),
                  description: e(a)("Select the hand you want to place.")
                }, {
                  default: k(() => [
                    i(Ba, {
                      modelValue: Ge.value,
                      "onUpdate:modelValue": t[14] || (t[14] = (o) => Ge.value = o),
                      options: ia,
                      config: q,
                      disabled: te.value || !(V.value || Me.value.wheel),
                      "aria-label": e(a)("Editing hand")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                n("div", fs, [
                  n("div", bs, [
                    n("strong", null, [
                      i(I, { name: "hand" }),
                      U(s(e(a)("Hand closure")), 1)
                    ]),
                    n("span", null, s(e(a)("Open or close the selected hand.")), 1)
                  ]),
                  n("div", ms, [
                    i(xa, {
                      "model-value": Math.round((Z.value[Ge.value].closure || 0) * 100),
                      min: "-100",
                      max: "100",
                      step: "1",
                      disabled: te.value || !V.value,
                      "aria-label": e(a)("Wheel hand closure"),
                      "onUpdate:modelValue": x,
                      onChange: nt
                    }, null, 8, ["model-value", "disabled", "aria-label"]),
                    n("output", null, s(e(a)(Math.round((Z.value[Ge.value].closure || 0) * 100))) + "%", 1)
                  ])
                ]),
                i(e(f), {
                  icon: "move",
                  title: e(a)("Edit mode"),
                  description: e(a)("Move the hand or adjust its angle.")
                }, {
                  default: k(() => [
                    i(Ba, {
                      modelValue: v.value,
                      "onUpdate:modelValue": t[15] || (t[15] = (o) => v.value = o),
                      options: We,
                      config: q,
                      disabled: te.value || !V.value,
                      "aria-label": e(a)("Edit mode")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "fine",
                  title: e(a)("Fine adjustment"),
                  description: e(a)("Reduce movement for precision."),
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: A.value,
                      "onUpdate:modelValue": t[16] || (t[16] = (o) => A.value = o),
                      disabled: te.value || !V.value,
                      "aria-label": e(a)("Fine adjustment")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"])
              ], 10, hs),
              ke.value && Y.value === "hands" && D.value === "wheel" ? (b(), _e(Ua, {
                key: 0,
                busy: W.value,
                onCopy: X
              }, null, 8, ["busy"])) : le("", !0)
            ])), [
              [
                e(Da),
                ke.value && Y.value === "hands" && D.value === "wheel",
                void 0,
                { force: !0 }
              ]
            ])
          ], 512), [
            [Oa, Y.value === "hands" && D.value === "wheel"]
          ]),
          h.value.available && Y.value === "arms" ? (b(), _("div", gs, [
            n("div", ps, [
              n("h3", {
                class: "hotw-section-title",
                "data-hotw-section": "position",
                tabindex: "-1",
                "data-hotw-icon": Ue.value === "position" ? "move" : "rotate"
              }, [
                i(I, {
                  name: Ue.value === "position" ? "move" : "rotate"
                }, null, 8, ["name"]),
                n("span", null, s(e(a)(Ue.value === "position" ? "Position" : "Rotation")), 1)
              ], 8, ws),
              n("div", ys, [
                n("div", ks, [
                  i(e(f), {
                    icon: "edit",
                    title: e(a)("Editing mode"),
                    description: e(a)("Turn on to adjust the body position."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        "model-value": !!V.value,
                        disabled: te.value,
                        "aria-label": e(a)("Enable editing"),
                        "onUpdate:modelValue": gl
                      }, null, 8, ["model-value", "disabled", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"])
                ]),
                n("div", {
                  class: fe(["hotw-setting-copy", { "hotw-disabled": !V.value || ve.value || Ve.value }])
                }, [
                  n("strong", null, s(e(a)("Adjustment")), 1),
                  n("span", null, s(e(a)("Drag the grid in any direction. Use the slider for {axis}.", { axis: e(a)((Ue.value === "position" ? "depth" : "twist") == "depth" ? "Depth" : "Twist") })), 1)
                ], 2),
                n("div", {
                  class: fe(["hotw-editor", { "hotw-disabled": !V.value || ve.value || Ve.value }])
                }, [
                  n("div", _s, [
                    i(Ct, {
                      ref_key: "bodyGrid",
                      ref: Ha,
                      class: "hotw-grid",
                      disabled: !V.value || ve.value || Ve.value,
                      onMove: Ml,
                      onFinish: nt,
                      tabindex: !V.value || ve.value || Ve.value ? -1 : 0,
                      "aria-disabled": !V.value || ve.value || Ve.value,
                      role: "group",
                      "aria-label": e(a)("Body placement grid"),
                      onKeydown: xl,
                      onPointerdown: Cl,
                      onPointermove: Yt,
                      onPointerup: ot,
                      onPointercancel: ot,
                      onLostpointercapture: ot
                    }, {
                      default: k(() => [
                        n("span", {
                          class: "hotw-point",
                          style: wa(dl.value)
                        }, null, 4)
                      ]),
                      _: 1
                    }, 8, ["disabled", "tabindex", "aria-disabled", "aria-label"]),
                    n("div", Cs, [
                      n("span", null, [
                        U(s(e(a)("Horizontal")) + " ", 1),
                        n("b", null, s(e(a)(at(ca.value[da.value[0]]))), 1)
                      ]),
                      n("span", null, [
                        U(s(e(a)("Vertical")) + " ", 1),
                        n("b", null, s(e(a)(at(ca.value[da.value[1]]))), 1)
                      ])
                    ])
                  ]),
                  i(It, {
                    vector: ca.value,
                    axes: da.value,
                    directions: Na.value,
                    extent: Ea.value,
                    step: zt.value,
                    rotation: Ue.value === "rotation",
                    disabled: !V.value || ve.value || Ve.value || gt.value,
                    format: at,
                    label: e(a)("Placement"),
                    onAxis: Sl,
                    onChange: nt
                  }, null, 8, ["vector", "axes", "directions", "extent", "step", "rotation", "disabled", "label"])
                ], 2)
              ])
            ]),
            we((b(), _("div", Ms, [
              n("h3", Ss, [
                i(I, { name: "settings" }),
                n("span", null, s(e(a)("Setup")), 1)
              ]),
              i(ut, {
                scope: "body",
                active: Y.value === "arms",
                disabled: te.value,
                onBusy: t[17] || (t[17] = (o) => Ve.value = o)
              }, null, 8, ["active", "disabled"]),
              n("fieldset", {
                class: fe(["hotw-options", { "hotw-disabled": te.value || !V.value }]),
                disabled: te.value || !V.value
              }, [
                i(e(f), {
                  icon: "move",
                  title: e(a)("Edit mode"),
                  description: e(a)("Move or rotate the seated driver before adjusting the hands.")
                }, {
                  default: k(() => [
                    i(Ba, {
                      modelValue: ue.value,
                      "onUpdate:modelValue": t[18] || (t[18] = (o) => ue.value = o),
                      options: We,
                      config: q,
                      disabled: te.value || !V.value,
                      "aria-label": e(a)("Body edit mode")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "fine",
                  title: e(a)("Fine adjustment"),
                  description: e(a)("Use smaller movement steps."),
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: Pe.value,
                      "onUpdate:modelValue": t[19] || (t[19] = (o) => Pe.value = o),
                      disabled: te.value || !V.value,
                      "aria-label": e(a)("Fine body adjustment")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"])
              ], 10, xs),
              n("h3", Vs, [
                i(I, { name: "posture" }),
                n("span", null, s(e(a)("Arm posture")), 1)
              ]),
              n("fieldset", {
                class: fe(["hotw-options", { "hotw-disabled": te.value }]),
                disabled: te.value
              }, [
                n("div", Bs, [
                  n("div", Es, [
                    n("strong", null, [
                      i(I, { name: "elbow-width" }),
                      U(s(e(a)("Elbow width")), 1)
                    ]),
                    n("span", null, s(e(a)("Positive values spread both elbows outward; negative values bring them inward. Shoulders and hands stay in place. Choose a value, then Apply.")), 1)
                  ]),
                  n("div", Ps, [
                    n("div", As, [
                      i(xa, {
                        value: Qa.value,
                        min: "-0.25",
                        max: "0.25",
                        step: "0.01",
                        disabled: te.value,
                        "aria-label": e(a)("Elbow width"),
                        onInput: Kl
                      }, null, 8, ["value", "disabled", "aria-label"]),
                      n("output", null, s(e(a)(Math.round(Qa.value * 100))) + "%", 1)
                    ]),
                    i(e(ce), {
                      accent: e(de).secondary,
                      disabled: te.value || !ua.value,
                      "aria-label": e(a)("Apply elbow width"),
                      onClick: Yl
                    }, {
                      default: k(() => [
                        U(s(e(a)("Apply")), 1)
                      ]),
                      _: 1
                    }, 8, ["accent", "disabled", "aria-label"]),
                    ua.value && V.value ? (b(), _("span", Hs, s(e(a)("Apply this value before saving.")), 1)) : le("", !0)
                  ])
                ]),
                i(e(f), {
                  icon: "elbow-bend",
                  title: e(a)("Natural elbows"),
                  description: e(a)("Keep a bend when the wheel is far from the driver."),
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: Z.value.arms.natural,
                      "onUpdate:modelValue": [
                        t[20] || (t[20] = (o) => Z.value.arms.natural = o),
                        zl
                      ],
                      disabled: te.value,
                      "aria-label": e(a)("Natural elbows")
                    }, null, 8, ["modelValue", "disabled", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                n("div", {
                  class: fe(["hotw-setting hotw-range-row", { "hotw-disabled": !Z.value.arms.natural }]),
                  "bng-nav-priority-container": ""
                }, [
                  n("div", Rs, [
                    n("strong", null, [
                      i(I, { name: "elbow-bend" }),
                      U(s(e(a)("Elbow bend")), 1)
                    ]),
                    n("span", null, s(e(a)("Negative values move the shoulders farther from the wheel; higher values move them closer. Limited by arm reach. Choose a value, then Apply.")), 1)
                  ]),
                  n("div", Ts, [
                    n("div", Is, [
                      i(xa, {
                        value: za.value,
                        min: "-0.25",
                        max: "0.25",
                        step: "0.01",
                        disabled: !Z.value.arms.natural || te.value,
                        "aria-label": e(a)("Elbow bend"),
                        onInput: Wl
                      }, null, 8, ["value", "disabled", "aria-label"]),
                      n("output", null, s(e(a)(Math.round(za.value * 100))) + "%", 1)
                    ]),
                    i(e(ce), {
                      accent: e(de).secondary,
                      disabled: te.value || !Z.value.arms.natural || !na.value,
                      "aria-label": e(a)("Apply elbow bend"),
                      onClick: Xl
                    }, {
                      default: k(() => [
                        U(s(e(a)("Apply")), 1)
                      ]),
                      _: 1
                    }, 8, ["accent", "disabled", "aria-label"]),
                    na.value && V.value ? (b(), _("span", Ls, s(e(a)("Apply this value before saving.")), 1)) : le("", !0)
                  ])
                ], 2)
              ], 10, $s),
              n("h3", Fs, [
                i(I, { name: "leg-posture" }),
                n("span", null, s(e(a)("Leg posture")), 1)
              ]),
              n("fieldset", {
                class: fe(["hotw-options", { "hotw-disabled": te.value }]),
                disabled: te.value
              }, [
                n("div", Us, [
                  n("div", Os, [
                    n("strong", null, [
                      i(I, { name: "leg-extension" }),
                      U(s(e(a)("Leg extension")), 1)
                    ]),
                    n("span", null, s(e(a)("Allow extra reach toward the pedals. Choose a value, then Apply.")), 1)
                  ]),
                  n("div", Ds, [
                    n("div", qs, [
                      i(xa, {
                        value: Za.value,
                        min: "0",
                        max: "1",
                        step: "0.01",
                        disabled: te.value,
                        "aria-label": e(a)("Leg extension"),
                        onInput: Gl
                      }, null, 8, ["value", "disabled", "aria-label"]),
                      n("output", null, s(e(a)(Math.round(Za.value * 100))) + "%", 1)
                    ]),
                    i(e(ce), {
                      accent: e(de).secondary,
                      disabled: te.value || !ra.value,
                      "aria-label": e(a)("Apply leg extension"),
                      onClick: Jl
                    }, {
                      default: k(() => [
                        U(s(e(a)("Apply")), 1)
                      ]),
                      _: 1
                    }, 8, ["accent", "disabled", "aria-label"]),
                    ra.value && V.value ? (b(), _("span", zs, s(e(a)("Apply this value before saving.")), 1)) : le("", !0)
                  ])
                ])
              ], 10, Ns),
              ke.value ? (b(), _e(Ua, {
                key: 0,
                busy: W.value,
                onCopy: X
              }, null, 8, ["busy"])) : le("", !0)
            ])), [
              [
                e(Da),
                ke.value,
                void 0,
                { force: !0 }
              ]
            ])
          ])) : le("", !0),
          we(i(Yn, {
            "footer-target": ze.value,
            "confirm-reset": De,
            active: Y.value === "feet" && !V.value && !ve.value,
            onBusy: t[21] || (t[21] = (o) => Re.value = o),
            onEditing: t[22] || (t[22] = (o) => Ze.value = o)
          }, kt({ _: 2 }, [
            ke.value && Y.value === "feet" ? {
              name: "tail",
              fn: k(() => [
                i(Ua, {
                  busy: W.value,
                  onCopy: X
                }, null, 8, ["busy"])
              ]),
              key: "0"
            } : void 0
          ]), 1032, ["footer-target", "active"]), [
            [Oa, Y.value === "feet" && !V.value && !ve.value]
          ]),
          Y.value === "character" ? (b(), _e(Ri, {
            key: 2,
            "confirm-reset": De,
            disabled: !!V.value || ve.value || Xa.value,
            onBusy: t[45] || (t[45] = (o) => Ee.value = o),
            onPassengerState: y
          }, kt({
            settings: k(() => [
              n("h3", js, [
                i(I, { name: "eye" }),
                n("span", null, s(e(a)("Visibility")), 1)
              ]),
              n("fieldset", Ws, [
                i(e(f), {
                  icon: "hand",
                  title: e(a)("Hands"),
                  description: e(a)("Show or hide the gloves."),
                  passenger: "visibility.hands",
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: P.value.visibility.hands,
                      "onUpdate:modelValue": [
                        t[23] || (t[23] = (o) => P.value.visibility.hands = o),
                        $e
                      ],
                      "aria-label": e(a)("Show hands")
                    }, null, 8, ["modelValue", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "arm",
                  title: e(a)("Arms"),
                  description: e(a)("Show or hide the sleeves and arms."),
                  passenger: "visibility.arms",
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: P.value.visibility.arms,
                      "onUpdate:modelValue": [
                        t[24] || (t[24] = (o) => P.value.visibility.arms = o),
                        $e
                      ],
                      "aria-label": e(a)("Show arms")
                    }, null, 8, ["modelValue", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "body",
                  title: e(a)("Upper body"),
                  description: e(a)("Show or hide the torso."),
                  passenger: "visibility.upperBody",
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: P.value.visibility.upperBody,
                      "onUpdate:modelValue": [
                        t[25] || (t[25] = (o) => P.value.visibility.upperBody = o),
                        $e
                      ],
                      "aria-label": e(a)("Show upper body")
                    }, null, 8, ["modelValue", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "feet",
                  title: e(a)("Lower body"),
                  description: e(a)("Show or hide the legs and shoes."),
                  passenger: "visibility.lowerBody",
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: P.value.visibility.lowerBody,
                      "onUpdate:modelValue": [
                        t[26] || (t[26] = (o) => P.value.visibility.lowerBody = o),
                        $e
                      ],
                      "aria-label": e(a)("Show lower body")
                    }, null, 8, ["modelValue", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"]),
                i(e(f), {
                  icon: "head",
                  title: e(a)("Head"),
                  description: e(a)("Show the head and helmet in external cameras. Hidden automatically in the driver camera."),
                  passenger: "visibility.head",
                  "switch-row": ""
                }, {
                  default: k(() => [
                    i(e(he), {
                      modelValue: P.value.visibility.head,
                      "onUpdate:modelValue": [
                        t[27] || (t[27] = (o) => P.value.visibility.head = o),
                        $e
                      ],
                      "aria-label": e(a)("Show head")
                    }, null, 8, ["modelValue", "aria-label"])
                  ]),
                  _: 1
                }, 8, ["title", "description"])
              ]),
              n("h3", Ks, [
                i(I, { name: "animation" }),
                n("span", null, s(e(a)("Animation")), 1)
              ]),
              n("section", {
                class: "hotw-animation-group",
                "aria-label": e(a)("Head animation")
              }, [
                n("h4", Js, [
                  i(I, { name: "head" }),
                  U(s(e(a)("Head")), 1)
                ]),
                n("fieldset", Ys, [
                  i(e(f), {
                    icon: "head",
                    title: e(a)("Head physics"),
                    description: e(a)("React to vehicle movement."),
                    passenger: "animation.headPhysics",
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.headPhysics,
                        "onUpdate:modelValue": [
                          t[28] || (t[28] = (o) => P.value.animation.headPhysics = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable head physics")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "head-straight",
                    title: e(a)("Look straight ahead"),
                    description: e(a)("Keep the head upright and level with the vehicle."),
                    passenger: "animation.headStraight",
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.headStraight,
                        "onUpdate:modelValue": [
                          t[29] || (t[29] = (o) => P.value.animation.headStraight = o),
                          $e
                        ],
                        "aria-label": e(a)("Look straight ahead")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "camera",
                    title: e(a)("Head follows camera"),
                    description: e(a)("Look toward the camera's position. With Look straight ahead on, the head only turns sideways."),
                    passenger: "animation.headMovement",
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.headMovement,
                        "onUpdate:modelValue": [
                          t[30] || (t[30] = (o) => P.value.animation.headMovement = o),
                          $e
                        ],
                        "aria-label": e(a)("Head follows camera")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "camera",
                    title: e(a)("Follow first-person view"),
                    description: e(a)("Turn the driver's head and eyes in the direction you look from the driver camera."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.headView,
                        "onUpdate:modelValue": [
                          t[31] || (t[31] = (o) => P.value.animation.headView = o),
                          $e
                        ],
                        "aria-label": e(a)("Follow first-person view")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "camera",
                    title: e(a)("Anchor driver camera to head"),
                    description: e(a)("More immersive. Turn off if you feel motion sick or prefer the original camera position."),
                    "bold-description": "",
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.cameraAtHead,
                        "onUpdate:modelValue": [
                          t[32] || (t[32] = (o) => P.value.animation.cameraAtHead = o),
                          $e
                        ],
                        "aria-label": e(a)("Anchor driver camera to head")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "eye",
                    title: e(a)("Eye animation"),
                    description: e(a)("Animate subtle eye movements and follow the camera when enabled. Turn off to keep the eyes looking straight ahead."),
                    passenger: "animation.eyes",
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.eyes,
                        "onUpdate:modelValue": [
                          t[33] || (t[33] = (o) => P.value.animation.eyes = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable eye animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  n("div", Xs, [
                    n("div", Qs, [
                      n("strong", null, [
                        i(I, { name: "head-tilt" }),
                        U(s(e(a)("Head tilt")), 1)
                      ]),
                      n("span", null, s(e(a)("Look down or up.")), 1)
                    ]),
                    n("div", Zs, [
                      n("div", eu, [
                        i(xa, {
                          modelValue: P.value.animation.headTilt,
                          "onUpdate:modelValue": t[34] || (t[34] = (o) => P.value.animation.headTilt = o),
                          modelModifiers: { number: !0 },
                          min: "-30",
                          max: "30",
                          step: "1",
                          "aria-label": e(a)("Head tilt"),
                          onChange: $e
                        }, null, 8, ["modelValue", "aria-label"]),
                        n("output", null, s(e(a)(P.value.animation.headTilt > 0 ? "+" : "")) + s(e(a)(P.value.animation.headTilt)) + "°", 1)
                      ]),
                      i(al, {
                        "model-value": T.value.animation.headTilt,
                        label: e(a)("Apply Head tilt to passengers"),
                        busy: w.value === "animation.headTilt",
                        "onUpdate:modelValue": t[35] || (t[35] = (o) => c("animation.headTilt", o))
                      }, null, 8, ["model-value", "label", "busy"])
                    ])
                  ])
                ]),
                n("div", au, [
                  n("div", tu, [
                    n("strong", null, [
                      i(I, { name: "camera" }),
                      U(s(e(a)("First-person cameras")), 1)
                    ]),
                    n("span", null, s(e(a)("Add the active vehicle camera to hide the driver's head in that view.")), 1)
                  ]),
                  n("div", lu, [
                    C.value.canRemove ? (b(), _e(e(ce), {
                      key: 0,
                      accent: e(de).secondary,
                      disabled: O.value,
                      onClick: t[36] || (t[36] = (o) => E("remove", C.value.current))
                    }, {
                      default: k(() => [
                        U(s(e(a)("Remove current camera")), 1)
                      ]),
                      _: 1
                    }, 8, ["accent", "disabled"])) : (b(), _e(e(ce), {
                      key: 1,
                      accent: e(de).secondary,
                      disabled: O.value || !C.value.canAdd,
                      onClick: t[37] || (t[37] = (o) => E("add", C.value.current))
                    }, {
                      default: k(() => [
                        U(s(e(a)("Add current camera")), 1)
                      ]),
                      _: 1
                    }, 8, ["accent", "disabled"])),
                    i(e(ce), {
                      accent: e(de).outlined,
                      "aria-expanded": ee.value,
                      "aria-controls": "hotw-first-person-camera-list",
                      onClick: t[38] || (t[38] = (o) => ee.value = !ee.value)
                    }, {
                      default: k(() => [
                        U(s(e(a)("Added cameras")) + " ", 1),
                        i(I, {
                          name: "chevron-right",
                          class: "hotw-camera-chevron"
                        })
                      ]),
                      _: 1
                    }, 8, ["accent", "aria-expanded"]),
                    we(n("ul", {
                      id: "hotw-first-person-camera-list",
                      "aria-label": e(a)("Added cameras")
                    }, [
                      (b(!0), _(ta, null, Sa(C.value.modes, (o) => (b(), _("li", {
                        key: o,
                        class: "hotw-camera-option"
                      }, [
                        n("span", null, s(o), 1),
                        i(e(ce), {
                          accent: e(de).outlined,
                          "aria-label": e(a)("Remove {name}", { name: o }),
                          title: e(a)("Remove {name}", { name: o }),
                          disabled: O.value,
                          onClick: ($) => E("remove", o)
                        }, {
                          default: k(() => [
                            i(I, { name: "trash" })
                          ]),
                          _: 1
                        }, 8, ["accent", "aria-label", "title", "disabled", "onClick"])
                      ]))), 128)),
                      C.value.modes.length ? le("", !0) : (b(), _("li", ou, s(e(a)("No cameras added.")), 1))
                    ], 8, nu), [
                      [Oa, ee.value]
                    ])
                  ])
                ])
              ], 8, Gs),
              n("section", {
                class: "hotw-animation-group",
                "aria-label": e(a)("Driving animation")
              }, [
                n("h4", su, [
                  i(I, { name: "wheel" }),
                  U(s(e(a)("Driving")), 1)
                ]),
                n("fieldset", uu, [
                  i(e(f), {
                    icon: "hand",
                    title: e(a)("One-handed driving"),
                    description: e(a)("Keep one hand on the wheel and rest the other on the gear lever, when available."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.relaxed,
                        "onUpdate:modelValue": [
                          t[39] || (t[39] = (o) => P.value.animation.relaxed = o),
                          $e
                        ],
                        disabled: aa.value || te.value,
                        "aria-label": e(a)("One-handed driving")
                      }, null, 8, ["modelValue", "disabled", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "wheel",
                    title: e(a)("Steering animation"),
                    description: e(a)("Move the hands with the steering wheel."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.steering,
                        "onUpdate:modelValue": [
                          t[40] || (t[40] = (o) => P.value.animation.steering = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable steering animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "pedal",
                    title: e(a)("Pedal animation"),
                    description: e(a)("Move the feet with the pedals."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.pedals,
                        "onUpdate:modelValue": [
                          t[41] || (t[41] = (o) => P.value.animation.pedals = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable pedal animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "wheel",
                    title: e(a)("Horn animation"),
                    description: e(a)("Reach for the horn while honking."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.horn,
                        "onUpdate:modelValue": [
                          t[42] || (t[42] = (o) => P.value.animation.horn = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable horn animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "shifter",
                    title: e(a)("Gear shift animation"),
                    description: e(a)("Animate shifts with the lever and paddles."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.shifting,
                        "onUpdate:modelValue": [
                          t[43] || (t[43] = (o) => P.value.animation.shifting = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable gear shift animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"]),
                  i(e(f), {
                    icon: "handbrake",
                    title: e(a)("Handbrake animation"),
                    description: e(a)("Animate handbrake use."),
                    "switch-row": ""
                  }, {
                    default: k(() => [
                      i(e(he), {
                        modelValue: P.value.animation.handbrake,
                        "onUpdate:modelValue": [
                          t[44] || (t[44] = (o) => P.value.animation.handbrake = o),
                          $e
                        ],
                        "aria-label": e(a)("Enable handbrake animation")
                      }, null, 8, ["modelValue", "aria-label"])
                    ]),
                    _: 1
                  }, 8, ["title", "description"])
                ])
              ], 8, iu)
            ]),
            _: 2
          }, [
            ke.value ? {
              name: "tail",
              fn: k(() => [
                i(Ua, {
                  busy: W.value,
                  onCopy: X
                }, null, 8, ["busy"])
              ]),
              key: "0"
            } : void 0
          ]), 1032, ["disabled"])) : le("", !0),
          Y.value === "debug" ? (b(), _("div", ru, [
            n("h3", du, [
              i(I, { name: "general" }),
              n("span", null, s(e(a)("General")), 1)
            ]),
            n("fieldset", cu, [
              i(e(f), {
                icon: "body",
                title: e(a)("Enable mod"),
                description: e(a)("Show HOTW characters. Turning this off restores the game's occupants. The current vehicle may reload."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    "model-value": P.value.general.enabled,
                    "aria-label": e(a)("Enable mod"),
                    "onUpdate:modelValue": t[46] || (t[46] = (o) => yl("enabled", o))
                  }, null, 8, ["model-value", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "description"]),
              i(e(f), {
                icon: "settings",
                title: e(a)("Language"),
                description: e(a)("Use the game's language or choose your own.")
              }, {
                default: k(() => [
                  i(Ba, {
                    modelValue: P.value.general.language,
                    "onUpdate:modelValue": [
                      t[47] || (t[47] = (o) => P.value.general.language = o),
                      $e
                    ],
                    options: m.value,
                    config: q,
                    disabled: te.value,
                    "aria-label": e(a)("Language")
                  }, null, 8, ["modelValue", "options", "disabled", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "description"]),
              i(e(f), {
                icon: "posture",
                title: e(a)("Limit limb stretching"),
                description: e(a)("Keep arms and legs within their natural reach."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    "model-value": P.value.general.limitLimbStretch,
                    "aria-label": e(a)("Limit limb stretching"),
                    "onUpdate:modelValue": t[48] || (t[48] = (o) => yl("limitLimbStretch", o))
                  }, null, 8, ["model-value", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "description"])
            ]),
            n("h3", vu, [
              i(I, { name: "configurations" }),
              n("span", null, s(e(a)("Configurations")), 1)
            ]),
            n("div", {
              class: "hotw-configurations",
              "aria-label": e(a)("Configuration status")
            }, [
              h.value.available ? (b(), _("div", fu, [
                n("strong", null, [
                  i(I, { name: "body" }),
                  U(s(e(a)("Body")), 1),
                  n("span", {
                    class: fe(["hotw-config-badge", { "is-configured": h.value.hasSavedBodyConfiguration || h.value.hasDefaultBodyConfiguration }])
                  }, s(e(a)(h.value.hasSavedBodyConfiguration ? "Saved" : h.value.hasDefaultBodyConfiguration ? "Included" : "Not configured")), 3)
                ]),
                n("p", null, s(e(a)(h.value.hasSavedBodyConfiguration ? "This vehicle has a saved body configuration." : h.value.hasDefaultBodyConfiguration ? "This vehicle uses a body configuration included with the mod." : "This vehicle uses the default body position.")), 1)
              ])) : le("", !0),
              h.value.available ? (b(), _("div", bu, [
                n("strong", null, [
                  i(I, { name: "wheel" }),
                  U(s(e(a)("Steering wheel")), 1),
                  n("span", {
                    class: fe(["hotw-config-badge", { "is-configured": h.value.hasSavedConfiguration || h.value.hasDefaultConfiguration }])
                  }, s(e(a)(h.value.hasSavedConfiguration ? "Saved" : h.value.hasDefaultConfiguration ? "Included" : "Not configured")), 3)
                ]),
                n("p", null, s(e(a)(h.value.hasSavedConfiguration ? "This steering wheel has a saved configuration." : h.value.hasDefaultConfiguration ? "This steering wheel uses a configuration included with the mod." : "This steering wheel has no configuration.")), 1)
              ])) : le("", !0),
              Xe.value ? (b(), _("div", mu, [
                n("strong", null, [
                  i(I, { name: "pedal" }),
                  U(s(e(a)("Pedals")), 1),
                  n("span", {
                    class: fe(["hotw-config-badge", { "is-configured": Xe.value.hasSavedConfiguration || Xe.value.hasDefaultConfiguration }])
                  }, s(e(a)(Xe.value.hasSavedConfiguration ? "Saved" : Xe.value.hasDefaultConfiguration ? "Included" : "Not configured")), 3)
                ]),
                n("p", null, s(e(a)(Xe.value.hasSavedConfiguration ? "These pedals have a saved configuration." : Xe.value.hasDefaultConfiguration ? "These pedals use a configuration included with the mod." : "These pedals have no saved configuration.")), 1)
              ])) : le("", !0),
              (b(!0), _(ta, null, Sa(Ye.value, (o) => (b(), _("div", {
                key: o.label,
                class: "hotw-saved-wheel hotw-config-card hotw-lever-status",
                role: "status"
              }, [
                n("strong", null, [
                  i(I, {
                    name: o.icon
                  }, null, 8, ["name"]),
                  U(s(e(a)(o.label)), 1),
                  n("span", {
                    class: fe(["hotw-config-badge", { "is-configured": o.configured }])
                  }, s(e(a)(o.badge)), 3)
                ]),
                n("p", null, s(e(a)(o.message)), 1)
              ]))), 128))
            ], 8, hu),
            n("h3", gu, [
              i(I, { name: "layers" }),
              n("span", null, s(e(a)("Debug overlay")), 1)
            ]),
            n("fieldset", pu, [
              i(e(f), {
                icon: "debug",
                title: e(a)("Enable debug"),
                description: e(a)("Show technical helpers around the driver."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    modelValue: P.value.debug.enabled,
                    "onUpdate:modelValue": [
                      t[49] || (t[49] = (o) => P.value.debug.enabled = o),
                      $e
                    ],
                    "aria-label": e(a)("Enable debug overlay")
                  }, null, 8, ["modelValue", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "description"]),
              i(e(f), {
                icon: "skeleton",
                title: e(a)("IK skeleton"),
                disabled: !P.value.debug.enabled,
                description: e(a)("Show the complete driver skeleton, including finger bones."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    modelValue: P.value.debug.skeleton,
                    "onUpdate:modelValue": [
                      t[50] || (t[50] = (o) => P.value.debug.skeleton = o),
                      $e
                    ],
                    disabled: !P.value.debug.enabled,
                    "aria-label": e(a)("Show IK skeleton")
                  }, null, 8, ["modelValue", "disabled", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "disabled", "description"]),
              i(e(f), {
                icon: "target",
                title: e(a)("Hand targets"),
                disabled: !P.value.debug.enabled,
                description: e(a)("Show contact points and wrist-to-target lines."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    modelValue: P.value.debug.targets,
                    "onUpdate:modelValue": [
                      t[51] || (t[51] = (o) => P.value.debug.targets = o),
                      $e
                    ],
                    disabled: !P.value.debug.enabled,
                    "aria-label": e(a)("Show hand targets")
                  }, null, 8, ["modelValue", "disabled", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "disabled", "description"]),
              i(e(f), {
                icon: "code",
                title: e(a)("Technical values"),
                disabled: !P.value.debug.enabled,
                description: e(a)("Show local coordinates beside each IK point."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    modelValue: P.value.debug.values,
                    "onUpdate:modelValue": [
                      t[52] || (t[52] = (o) => P.value.debug.values = o),
                      $e
                    ],
                    disabled: !P.value.debug.enabled,
                    "aria-label": e(a)("Show technical values")
                  }, null, 8, ["modelValue", "disabled", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "disabled", "description"]),
              i(e(f), {
                icon: "wheel",
                title: e(a)("Wheel reference"),
                disabled: !P.value.debug.enabled,
                description: e(a)("Show wheel center, hand contacts and normal axis."),
                "switch-row": ""
              }, {
                default: k(() => [
                  i(e(he), {
                    modelValue: P.value.debug.wheel,
                    "onUpdate:modelValue": [
                      t[53] || (t[53] = (o) => P.value.debug.wheel = o),
                      $e
                    ],
                    disabled: !P.value.debug.enabled,
                    "aria-label": e(a)("Show wheel reference")
                  }, null, 8, ["modelValue", "disabled", "aria-label"])
                ]),
                _: 1
              }, 8, ["title", "disabled", "description"])
            ])
          ])) : le("", !0),
          ke.value ? le("", !0) : (b(), _e(Ua, {
            key: 4,
            busy: W.value,
            onCopy: X
          }, null, 8, ["busy"]))
        ], 8, Xi))
      ], 38)), [
        [
          e(Da),
          !ke.value,
          void 0,
          { force: !0 }
        ]
      ]),
      we(n("aside", {
        ref_key: "editorFooter",
        ref: L,
        class: "hotw-editor-footer",
        "aria-label": e(a)("Editing actions")
      }, [
        n("div", {
          ref_key: "editorActions",
          ref: ze
        }, [
          Va.value ? (b(), _e(Tl, {
            key: ge.value,
            kind: D.value,
            side: D.value === "wheel" ? Ge.value : void 0,
            editor: Ia.value,
            disabled: te.value || Be.value || !P.value.general.enabled,
            onBusy: t[54] || (t[54] = (o) => Fe.value = o),
            onOpened: t[55] || (t[55] = (o) => Ia.value === 0 && yt(D.value)),
            onError: Te
          }, null, 8, ["kind", "side", "editor", "disabled"])) : le("", !0),
          Va.value || Y.value === "arms" && V.value ? (b(), _("div", yu, [
            i(e(ce), {
              class: "hotw-reset",
              accent: e(de).outlined,
              onClick: Zl,
              disabled: te.value || Be.value || !ll.value
            }, {
              default: k(() => [
                i(I, { name: "reset" }),
                U(" " + s(Il.value), 1)
              ]),
              _: 1
            }, 8, ["accent", "disabled"]),
            n("footer", ku, [
              i(e(ce), {
                accent: e(de).secondary,
                onClick: t[56] || (t[56] = (o) => $l(!1)),
                disabled: te.value || Be.value
              }, {
                default: k(() => [
                  i(I, { name: "close" }),
                  U(" " + s(e(a)("Cancel")), 1)
                ]),
                _: 1
              }, 8, ["accent", "disabled"]),
              i(e(ce), {
                accent: e(de).main,
                onClick: t[57] || (t[57] = (o) => $l(!0)),
                disabled: te.value || Be.value || na.value || ua.value || ra.value
              }, {
                default: k(() => [
                  i(I, { name: "check" }),
                  U(" " + s(e(a)("Save")), 1)
                ]),
                _: 1
              }, 8, ["accent", "disabled"])
            ])
          ])) : le("", !0)
        ], 512)
      ], 8, wu), [
        [Oa, aa.value]
      ])
    ], 42, Ni)), [
      [e(tl), { scopeId: "hotw-settings", activateOnMount: !0, trapPolicy: "controller-only", bubbleWhitelistEvents: ["tab_l", "tab_r", "menu"], canDeactivate: () => !aa.value }],
      [e(fa), ol, "subtab_l,subtab_r"],
      [e(fa), Nl, "back"]
    ]);
  }
};
function wr(element, props) {
  const app = window.Vue.createApp(_u, props);
  app.mount(element);
  return () => app.unmount();
}
export {
  _u as CalibrationMain,
  wr as mountHotwPanel
};
