// Loads the lab list, shows the code, and runs it with Pyodide.
const LABS = "../labs/";
const $ = (id) => document.getElementById(id);
let pyodide;

async function loadLabs() {
  const res = await fetch(LABS + "manifest.json");
  const { labs } = await res.json();
  // This page runs the one-file labs. Step labs open on index.html.
  for (const lab of labs.filter((l) => l.file.endsWith(".py"))) {
    const opt = document.createElement("option");
    opt.value = lab.file;
    opt.textContent = `${lab.id}: ${lab.title}`;
    $("lab").appendChild(opt);
  }
  await showLab();
}

async function showLab() {
  const res = await fetch(LABS + $("lab").value);
  $("code").value = await res.text();
  $("out").textContent = "";
}

async function run() {
  $("run").disabled = true;
  $("out").textContent = "";
  const lines = [];
  pyodide.setStdout({ batched: (s) => lines.push(s) });
  pyodide.setStderr({ batched: (s) => lines.push(s) });
  try {
    await pyodide.loadPackagesFromImports($("code").value);
    await pyodide.runPythonAsync($("code").value);
  } catch (err) {
    lines.push(String(err));
  }
  $("out").textContent = lines.join("\n");
  $("run").disabled = false;
}

async function start() {
  await loadLabs();
  pyodide = await loadPyodide();
  $("status").textContent = "Ready. Pick a lab, edit the code if you like, and press Run.";
  $("run").disabled = false;
}

$("lab").addEventListener("change", showLab);
$("run").addEventListener("click", run);
start().catch((e) => ($("status").textContent = "Could not start: " + e));
