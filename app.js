"use strict";
const $ = (id) => document.getElementById(id);
const {
  rows,
  duplicates,
  profileCount,
  models,
  chosen,
  sizes,
  rates,
  validation,
} = window.STUDY;
const n = sizes.test,
  positive = rates.test;
const names = {
  trees: "Boosted trees",
  linear: "Logistic regression",
  random: "Random",
};
const pct = (f) => (100 * f).toFixed(1) + "%";
const fmt = (n) => n.toLocaleString("en-US");
const colors = { trees: "#a43b14", linear: "#08675e", random: "#65736d" };
function found(key, k) {
  return key === "random" ? (k * positive) / n : models[key].hits[k];
}
function chart(k, active) {
  const svg = $("graph");
  const w = Math.max(250, Math.floor(svg.clientWidth)),
    h = Math.floor(svg.clientHeight);
  const left = 35,
    right = w - 14,
    bottom = h - 47,
    top = 30;
  const x = (a) => left + ((right - left) * a) / n;
  const y = (b) => bottom - ((bottom - top) * b) / positive;
  const pieces = [];
  const line = (x1, y1, x2, y2, color, dash = "") =>
    pieces.push(
      `<line x1="${x1}" x2="${x2}" y1="${y1}" y2="${y2}" stroke="${color}" stroke-dasharray="${dash}"/>`,
    );
  const label = (a, b, str, anchor = "middle", cl = "") =>
    pieces.push(
      `<text x="${a}" y="${b}" text-anchor="${anchor}" class="${cl}">${str}</text>`,
    );
  const hit = found(active, k);
  label(0, 14, "Departures included", "start");
  for (let i = 0; i <= 4; i++) {
    const v = Math.round((positive * i) / 4);
    line(left, y(v), right, y(v), "#d1d8d2");
    label(left - 8, y(v) + 4, v, "end");
    const j = Math.round((n * i) / 4);
    label(x(j), bottom + 18, j);
  }
  label((left + right) / 2, h - 4, "Customers reviewed");
  const other = active === "trees" ? "linear" : "trees";
  for (const name of ["random", other, active]) {
    const path =
      name === "random"
        ? "M" + x(0) + " " + y(0) + " L" + x(n) + " " + y(positive)
        : models[name].hits
            .map(
              (v, i) =>
                (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1),
            )
            .join(" ");
    const dash = { trees: "", linear: "8 5", random: "2 4" }[name];
    pieces.push(
      `<path d="${path}" stroke="${colors[name]}" stroke-width="${name === active ? 3 : 2}" stroke-dasharray="${dash}" fill="none"/>`,
    );
  }
  line(x(k), bottom, x(k), y(hit), "#343d38", "4 3");
  pieces.push(
    `<circle cx="${x(k)}" cy="${y(hit)}" r="5.5" fill="${colors[active]}" stroke="white" stroke-width="2"/>`,
  );
  const place = x(k) > right - 112 ? x(k) - 107 : x(k) + 9;
  const v = y(hit) < top + 30 ? y(hit) + 12 : y(hit) - 33;
  pieces.push(
    `<rect x="${place}" y="${v}" width="98" height="25" fill="#fff" stroke="#bfcac4" rx="4"/>`,
  );
  label(place + 49, v + 17, hit + " of " + positive, "middle", "annotation");
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  svg.innerHTML = pieces.join("");
}
function render() {
  const k = Number($("slots").value);
  const active = $("model").value,
    h = found(active, k);
  $("limit").textContent = k;
  for (const b of $("presets").children)
    b.setAttribute("aria-pressed", Number(b.value) === k);
  $("hit").textContent = h + " of " + positive + " departures in the list";
  const stayed = k - h;
  const missed = positive - h;
  $("impact").textContent =
    `${stayed} ${stayed === 1 ? "customer" : "customers"} in this group stayed. ` +
    `${missed} ${missed === 1 ? "departure is" : "departures are"} outside the list.`;
  $("description").textContent =
    `The top ${pct(k / n)} of this ranking includes ${pct(h / positive)} of recorded departures.`;
  $("metrics").innerHTML = Object.keys(names)
    .map((key) => {
      const hits = found(key, k);
      const row = [
        names[key],
        key === "random" ? hits.toFixed(1) : hits,
        pct(hits / k),
        pct(hits / positive),
        (hits / k / (positive / n)).toFixed(2) + "×",
      ];
      return (
        '<tr class="' +
        (active === key ? "picked" : "") +
        '">' +
        row.map((v) => "<td>" + v + "</td>").join("") +
        "</tr>"
      );
    })
    .join("");
  chart(k, active);
}
$("population").textContent = "of " + n;
$("slots").max = n;
$("slots").value = Math.ceil(n * 0.1);
$("model").value = chosen;
$("source").textContent =
  fmt(rows) +
  " telecom records. Compare two ways to prioritize a limited outreach budget on " +
  n +
  " held-out customers.";
$("split").textContent =
  fmt(rows) +
  " records include " +
  duplicates +
  " repeated rows. " +
  fmt(profileCount) +
  " distinct profiles were split together by feature values. " +
  fmt(sizes.train) +
  " rows trained the models, " +
  sizes.valid +
  " were used for selection and " +
  n +
  " were held out.";
$("val").textContent =
  "The initial model was selected on validation data. With " +
  validation.budget +
  " slots, boosted trees included " +
  validation.found.trees +
  " departures versus " +
  validation.found.linear +
  " for logistic regression. That choice was fixed before test scoring.";
$("test").textContent =
  "Test average precision was " +
  models.trees.ap.toFixed(3) +
  " for trees and " +
  models.linear.ap.toFixed(3) +
  " for logistic regression. The positive rate was " +
  pct(positive / n) +
  ".";
for (const p of [5, 10, 20, 50]) {
  const b = document.createElement("button");
  b.textContent = p + "%";
  b.value = Math.ceil((n * p) / 100);
  b.onclick = () => {
    $("slots").value = b.value;
    render();
  };
  $("presets").append(b);
}
$("slots").oninput = render;
$("model").onchange = render;
$("method").onclick = () => $("methodology").showModal();
$("save").onclick = () => {
  const csv = [
    "capacity,tree_hits,linear_hits,expected_at_random",
    ...Array.from({ length: n }, (_, i) =>
      [
        i + 1,
        found("trees", i + 1),
        found("linear", i + 1),
        found("random", i + 1).toFixed(4),
      ].join(","),
    ),
  ];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([csv.join("\r\n")], { type: "text/csv" }),
  );
  link.download = "retention-capacity.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
render();
new ResizeObserver(() =>
  chart(Number($("slots").value), $("model").value),
).observe($("graph"));
