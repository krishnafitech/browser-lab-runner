/* Lab page: lists the labs, runs Python in the browser with Pyodide, and checks each step.
   Put <div data-lab-runner></div> on a page and load this file. Nothing is sent to a server. */
(function () {
  "use strict";
  var script = document.currentScript;
  var cfg = window.LabRunnerConfig || {};
  var PYODIDE = cfg.pyodideURL || "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
  var DEFAULT_BASE = cfg.base || (script && script.src ? script.src.replace(/web\/lab\.js(\?.*)?$/, "") : "../");
  var python = null;      // promise of the loaded runtime
  var written = {};       // data files already copied into the runtime

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) { n.className = cls; }
    if (text !== undefined && text !== null) { n.textContent = text; }
    return n;
  }

  /* Plain text to paragraphs. `code` between backticks becomes <code>. No HTML is taken from the lab file. */
  function rich(text, cls) {
    var box = el("div", cls);
    String(text || "").split(/\n\s*\n/).forEach(function (para) {
      if (!para.trim()) { return; }
      var p = el("p");
      para.trim().split(/(`[^`]+`)/).forEach(function (part) {
        if (part.length > 2 && part.charAt(0) === "`" && part.charAt(part.length - 1) === "`") {
          p.appendChild(el("code", null, part.slice(1, -1)));
        } else if (part) {
          p.appendChild(document.createTextNode(part));
        }
      });
      box.appendChild(p);
    });
    return box;
  }

  /* Progress and edits stay in this browser only. */
  function readState(id) {
    try { return JSON.parse(localStorage.getItem("labrunner:v1:" + id)) || {}; } catch (e) { return {}; }
  }
  function writeState(id, state) {
    try { localStorage.setItem("labrunner:v1:" + id, JSON.stringify(state)); } catch (e) { /* private mode: nothing is kept */ }
  }
  function clearState(id) {
    try { localStorage.removeItem("labrunner:v1:" + id); } catch (e) { /* nothing to clear */ }
  }
  function doneCount(lab, state) {
    var done = state.done || {};
    return lab.steps.filter(function (s, i) { return done[i]; }).length;
  }

  function getJSON(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) { throw new Error("Could not load " + url + " (" + r.status + ")"); }
      return r.json();
    });
  }
  function getText(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) { throw new Error("Could not load " + url + " (" + r.status + ")"); }
      return r.text();
    });
  }

  function loadLabs(base) {
    return getJSON(base + "labs/manifest.json").then(function (m) {
      var entries = (m.labs || []).filter(function (e) { return e.listed !== false; });
      return Promise.all(entries.map(function (e) {
        if (/\.json$/.test(e.file)) { return getJSON(base + "labs/" + e.file); }
        return getText(base + "labs/" + e.file).then(function (code) {
          return { id: e.id, title: e.title, track: "", part: "Free run", level: "", minutes: 0, summary: "", steps: [{ title: "Run and change the code", code: code }] };
        });
      }));
    });
  }

  function loadPython(say) {
    if (!python) {
      say("Loading Python. The first time takes a little while.");
      python = new Promise(function (resolve, reject) {
        var start = function () { window.loadPyodide({ indexURL: PYODIDE }).then(resolve, reject); };
        if (window.loadPyodide) { start(); return; }
        var s = document.createElement("script");
        s.src = PYODIDE + "pyodide.js";
        s.onload = start;
        s.onerror = function () { reject(new Error("Python could not be downloaded. Check the connection and press Run again.")); };
        document.head.appendChild(s);
      });
      python.catch(function () { python = null; });
    }
    return python;
  }

  function copyData(py, base, lab) {
    return Promise.all((lab.data || []).map(function (name) {
      if (written[name]) { return null; }
      return getText(base + "data/" + name).then(function (text) {
        // Full paths: the runtime builds folders from the root, not from the working folder.
        var full = py.FS.cwd() + "/" + name;
        py.FS.mkdirTree(full.split("/").slice(0, -1).join("/"));
        py.FS.writeFile(full, text);
        written[name] = true;
      });
    }));
  }

  /* Some modules, such as sqlite3, are a separate download. A lab names them in "packages". */
  function loadPackages(py, lab) {
    var names = lab.packages || [];
    return names.length ? Promise.resolve(py.loadPackage(names)) : Promise.resolve();
  }

  /* Keep the part of a Python error a reader can use. */
  function cleanError(err) {
    var lines = String(err && err.message ? err.message : err).replace(/\s+$/, "").split("\n");
    var from = -1;
    lines.forEach(function (l, i) { if (from < 0 && l.indexOf('File "<exec>"') >= 0) { from = i; } });
    return (from >= 0 ? lines.slice(from) : lines.slice(-1)).join("\n").replace(/File "<exec>", /g, "");
  }
  function lastLine(err) {
    var lines = String(err && err.message ? err.message : err).replace(/\s+$/, "").split("\n");
    var last = lines[lines.length - 1] || "";
    if (/^AssertionError/.test(last)) { last = last.replace(/^AssertionError:?\s*/, "") || "Not yet."; }
    return last;
  }
  /* Phones turn straight quotes into curly ones. Python needs straight quotes. */
  function straighten(code) {
    return code.replace(/[\u201C\u201D]/g, '"').replace(/[\u2018\u2019]/g, "'");
  }

  /* Grow a text box to fit what is in it, so nothing hides behind a scroll bar. */
  function fit(box) {
    box.style.height = "auto";
    box.style.height = (box.scrollHeight + 4) + "px";
  }

  function mount(root) {
    var base = root.getAttribute("data-base") || DEFAULT_BASE;
    var fixed = root.getAttribute("data-lab") || "";
    root.classList.add("labrunner");
    if (cfg.css !== false && !document.querySelector("link[data-labrunner-css]")) {
      var link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = base + "web/lab.css";
      link.setAttribute("data-labrunner-css", "1");
      document.head.appendChild(link);
    }
    root.textContent = "Loading the labs.";
    loadLabs(base).then(function (labs) {
      var show = function () {
        var m = /lab=([\w-]+)/.exec(window.location.hash);
        var id = fixed || (m ? m[1] : "");
        var lab = labs.filter(function (l) { return l.id === id; })[0];
        root.textContent = "";
        if (lab) { showLab(root, base, lab, !fixed); } else { showList(root, labs); }
      };
      window.addEventListener("hashchange", function () { show(); if (/lab=/.test(window.location.hash)) { root.scrollIntoView(); } });
      show();
    }).catch(function (e) {
      root.textContent = "The labs could not be loaded. " + e.message;
    });
  }

  function showList(root, labs) {
    var groups = [];
    labs.forEach(function (lab) {
      var name = [lab.track, lab.part].filter(Boolean).join(" · ");
      var g = groups.filter(function (x) { return x.name === name; })[0];
      if (!g) { g = { name: name, labs: [] }; groups.push(g); }
      g.labs.push(lab);
    });
    groups.forEach(function (g) {
      root.appendChild(el("h3", "lr-group", g.name));
      var list = el("div", "lr-list");
      g.labs.forEach(function (lab) {
        var state = readState(lab.id);
        var n = doneCount(lab, state);
        var item = el("div", "lr-item");
        var a = el("a", "lr-item-title", lab.title);
        a.href = "#lab=" + lab.id;
        item.appendChild(a);
        if (lab.summary) { item.appendChild(el("p", "lr-item-summary", lab.summary)); }
        var meta = [lab.topic, lab.level, lab.minutes ? lab.minutes + " min" : "", lab.steps.length + (lab.steps.length === 1 ? " step" : " steps")].filter(Boolean).join(" · ");
        var line = el("p", "lr-item-meta", meta);
        if (n) { line.appendChild(el("span", "lr-progress", n === lab.steps.length ? "Done" : n + " of " + lab.steps.length + " done")); }
        item.appendChild(line);
        list.appendChild(item);
      });
      root.appendChild(list);
    });
  }

  function showLab(root, base, lab, withBack) {
    var state = readState(lab.id);
    state.done = state.done || {}; state.code = state.code || {}; state.paste = state.paste || {};

    if (withBack) {
      var back = el("a", "lr-back", "All labs");
      back.href = "#labs";
      root.appendChild(back);
    }
    root.appendChild(el("h2", "lr-title", lab.title));
    if (lab.summary) { root.appendChild(el("p", "lr-summary", lab.summary)); }
    var progress = el("span", "lr-progress");
    var meta = el("p", "lr-meta", [lab.topic, lab.level, lab.minutes ? lab.minutes + " min" : ""].filter(Boolean).join(" · "));
    meta.appendChild(progress);
    root.appendChild(meta);
    var status = el("p", "lr-status", "Python runs in your browser. It loads the first time you press Run, about 10 MB, and the browser keeps it after that.");
    status.setAttribute("aria-live", "polite");
    root.appendChild(status);
    if (lab.setup) {
      var setup = el("details", "lr-setup");
      setup.appendChild(el("summary", null, "Setup code"));
      setup.appendChild(el("p", "lr-note", "This runs before every step. It reads the data and defines the names the steps use."));
      setup.appendChild(el("pre", "lr-pre", lab.setup));
      root.appendChild(setup);
    }
    var finish = el("div", "lr-finish");
    var sections = [];

    function refresh() {
      var n = doneCount(lab, state);
      progress.textContent = n + " of " + lab.steps.length + " steps done";
      sections.forEach(function (s, i) { s.classList.toggle("is-done", !!state.done[i]); });
      finish.textContent = "";
      if (n === lab.steps.length) {
        finish.appendChild(el("p", "lr-finish-title", "Lab complete"));
        if (lab.finish) { finish.appendChild(el("p", null, lab.finish)); }
      }
    }
    function markDone(i) { state.done[i] = true; writeState(lab.id, state); refresh(); }

    lab.steps.forEach(function (step, i) {
      var sec = el("section", "lr-step");
      sections.push(sec);
      var h = el("h3", "lr-step-title");
      h.appendChild(el("span", "lr-num", String(i + 1)));
      h.appendChild(document.createTextNode(step.title));
      h.appendChild(el("span", "lr-done", "done"));
      sec.appendChild(h);
      if (step.text) { sec.appendChild(rich(step.text, "lr-text")); }

      if (step.prompt) {
        var pbox = el("div", "lr-prompt");
        pbox.appendChild(el("pre", "lr-pre", step.prompt));
        var copy = el("button", "lr-btn", "Copy the prompt");
        copy.type = "button";
        copy.addEventListener("click", function () {
          var ok = function () { copy.textContent = "Copied"; window.setTimeout(function () { copy.textContent = "Copy the prompt"; }, 1600); };
          if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(step.prompt).then(ok, function () {}); }
        });
        pbox.appendChild(copy);
        sec.appendChild(pbox);
      }

      var paste = null;
      if (step.paste) {
        var lab_ = el("label", "lr-label", step.paste.label || "Text");
        paste = el("textarea", "lr-paste");
        paste.rows = 6;
        paste.value = state.paste[i] !== undefined ? state.paste[i] : (step.paste.sample || "");
        paste.addEventListener("input", function () { state.paste[i] = paste.value; writeState(lab.id, state); fit(paste); });
        lab_.appendChild(paste);
        sec.appendChild(lab_);
      }

      var code = null;
      if (step.code) {
        code = el("textarea", "lr-code");
        code.value = state.code[i] !== undefined ? state.code[i] : step.code;
        code.rows = Math.max(3, code.value.split("\n").length);
        code.spellcheck = false;
        code.setAttribute("autocapitalize", "off");
        code.setAttribute("autocomplete", "off");
        code.setAttribute("autocorrect", "off");
        code.setAttribute("aria-label", "Code for step " + (i + 1));
        code.addEventListener("input", function () { state.code[i] = code.value; writeState(lab.id, state); fit(code); });
        code.addEventListener("keydown", function (e) {
          if (e.key !== "Tab" || e.shiftKey) { return; }
          e.preventDefault();
          var a = code.selectionStart;
          code.value = code.value.slice(0, a) + "    " + code.value.slice(code.selectionEnd);
          code.selectionStart = code.selectionEnd = a + 4;
          state.code[i] = code.value; writeState(lab.id, state);
        });
        sec.appendChild(code);
      }

      var actions = el("div", "lr-actions");
      var out = el("pre", "lr-out");
      var result = el("p", "lr-result");
      var hint = el("p", "lr-hint", step.hint || "");
      out.hidden = true; hint.hidden = true;
      result.setAttribute("aria-live", "polite");
      var buttons = [];
      function button(label, fn, cls) {
        var b = el("button", "lr-btn" + (cls ? " " + cls : ""), label);
        b.type = "button";
        b.addEventListener("click", fn);
        actions.appendChild(b);
        buttons.push(b);
        return b;
      }

      function run(withCheck) {
        buttons.forEach(function (b) { b.disabled = true; });
        result.textContent = ""; result.className = "lr-result";
        var lines = [];
        loadPython(function (t) { status.textContent = t; }).then(function (py) {
          return Promise.all([copyData(py, base, lab), loadPackages(py, lab)]).then(function () { return py; });
        }).then(function (py) {
          status.textContent = "Python is ready.";
          py.setStdout({ batched: function (s) { lines.push(s); } });
          py.setStderr({ batched: function (s) { lines.push(s); } });
          var ns = py.toPy({ __name__: "__lab__" });
          var ran = false;
          try {
            if (lab.setup) { py.runPython(lab.setup, { globals: ns }); }
            if (step.paste) { ns.set(step.paste.var, paste.value); }
            if (step.lang === "sql") {
              // The setup code defines run_sql. It prints the answer and returns the rows.
              ns.set("sql_text", straighten(code.value));
              py.runPython("result = run_sql(sql_text)", { globals: ns });
            } else {
              py.runPython(straighten(code.value), { globals: ns });
            }
            ran = true;
          } catch (e) {
            lines.push(step.lang === "sql" ? lastLine(e).replace(/^sqlite3\.\w+: /, "SQL error: ") : cleanError(e));
            result.textContent = "The code stopped with an error. Read the last line above, fix it and run again.";
            result.className = "lr-result is-error";
          }
          if (ran && step.check && withCheck) {
            try {
              py.runPython(step.check, { globals: ns });
              result.textContent = "Correct.";
              result.className = "lr-result is-pass";
              markDone(i);
            } catch (e) {
              result.textContent = lastLine(e);
              result.className = "lr-result is-fail";
            }
          } else if (ran && !step.check) {
            markDone(i);
          }
          ns.destroy();
          out.textContent = lines.join("\n");
          out.hidden = false;
        }).catch(function (e) {
          status.textContent = (e && e.message) ? e.message : "Python could not start. Reload the page and press Run again.";
        }).then(function () {
          buttons.forEach(function (b) { b.disabled = false; });
        });
      }

      if (code) {
        button("Run", function () { run(false); }, "is-main");
        if (step.check) { button("Check", function () { run(true); }, "is-main"); }
        if (step.hint) { button("Hint", function () { hint.hidden = !hint.hidden; }); }
        if (step.solution) {
          button("Show the solution", function () {
            code.value = step.solution;
            fit(code);
            state.code[i] = code.value; writeState(lab.id, state);
          });
        }
        button("Reset step", function () {
          code.value = step.code;
          fit(code);
          if (paste) { paste.value = step.paste.sample || ""; delete state.paste[i]; fit(paste); }
          delete state.code[i]; delete state.done[i];
          writeState(lab.id, state);
          out.hidden = true; out.textContent = ""; result.textContent = ""; hint.hidden = true;
          refresh();
        });
      } else {
        button("Mark as done", function () { markDone(i); }, "is-main");
      }
      sec.appendChild(actions);
      sec.appendChild(hint);
      sec.appendChild(out);
      sec.appendChild(result);
      root.appendChild(sec);
    });

    root.appendChild(finish);
    Array.prototype.forEach.call(root.querySelectorAll("textarea"), fit);
    var reset = el("button", "lr-btn lr-reset", "Reset this lab");
    reset.type = "button";
    reset.addEventListener("click", function () {
      if (!window.confirm("Clear your progress and your edits for this lab?")) { return; }
      clearState(lab.id);
      root.textContent = "";
      showLab(root, base, lab, withBack);
    });
    root.appendChild(reset);
    refresh();
  }

  window.LabRunner = { mount: mount };
  var start = function () { Array.prototype.forEach.call(document.querySelectorAll("[data-lab-runner]"), mount); };
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", start); } else { start(); }
})();
