(function () {
  "use strict";

  var $ = function (id) { return document.getElementById(id); };

  var SAMPLE_EXTRATO =
    "data;descricao;valor\n" +
    "02/12/2026;PAGAMENTO FATURA 2026/118 CONSTRUTORA ALVES LDA;-1250,00\n" +
    "03/12/2026;TRF PARA CLINICA SAO JOAO;-480,50\n" +
    "05/12/2026;PAG FAT 2026-119 JOAO PEREIRA;-320,00\n" +
    "09/12/2026;TRANSF PADARIA DO BAIRRO LDA;-89,90\n" +
    "10/12/2026;PAGAMENTO FATURA 2026/120 MOVEIS NORTE;-2100,00\n" +
    "12/12/2026;TRF RENDA LOJA CENTRO;-1500,00\n" +
    "14/12/2026;TRANSFERENCIA JOAO SILVA;-640,00\n" +
    "15/12/2026;PAG FAT 2026-121 MARCELO SILVA;-75,00\n";

  var SAMPLE_FATURAS =
    "numero;cliente;data;valor\n" +
    "2026/118;Construtora Alves, Lda.;28/11/2026;1250,00\n" +
    "2026/119;Joao Pereira;01/12/2026;320,00\n" +
    "2026/120;Moveis Norte, S.A.;02/12/2026;2100,00\n" +
    "2026/121;Marcelo Silva;10/12/2026;75,00\n" +
    "2026/122;Clinica Sao Joao;20/11/2026;480,50\n" +
    "2026/123;Padaria do Bairro Lda;05/12/2026;89,90\n" +
    "2026/124;Obra Nova Lda;08/12/2026;640,00\n" +
    "2026/125;Livraria Central Lda;12/12/2026;230,00\n";

  var STOP = { lda: 1, sa: 1, s: 1, a: 1, unipessoal: 1, e: 1, de: 1, da: 1, do: 1, dos: 1, das: 1, para: 1, com: 1,
    pagamento: 1, pag: 1, pagto: 1, fatura: 1, fat: 1, trf: 1, transferencia: 1, transf: 1, ref: 1, mb: 1, way: 1, dd: 1, cc: 1, compra: 1, doc: 1, liquidacao: 1 };

  function norm(s) {
    return String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[^a-z0-9]+/g, " ").trim();
  }

  function tokens(s) {
    return norm(s).split(" ").filter(function (t) { return t.length > 1 && !STOP[t] && !/^\d+$/.test(t); });
  }

  function parseAmount(raw) {
    var s = String(raw || "").replace(/[^\d.,\-]/g, "").trim();
    if (!s) return NaN;
    var lastComma = s.lastIndexOf(","), lastDot = s.lastIndexOf(".");
    if (lastComma > -1 && lastDot > -1) {
      if (lastComma > lastDot) s = s.replace(/\./g, "").replace(",", ".");
      else s = s.replace(/,/g, "");
    } else if (lastComma > -1) {
      s = s.replace(",", ".");
    }
    return parseFloat(s);
  }

  function parseDate(raw) {
    var s = String(raw || "").trim();
    var m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})/);
    if (m) return new Date(+m[1], +m[2] - 1, +m[3]);
    m = s.match(/^(\d{1,2})[\/.\-](\d{1,2})[\/.\-](\d{2,4})/);
    if (m) {
      var y = +m[3]; if (y < 100) y += 2000;
      return new Date(y, +m[2] - 1, +m[1]);
    }
    return null;
  }

  function splitLines(text) {
    return String(text || "").replace(/\r/g, "").split("\n").map(function (l) { return l.trim(); })
      .filter(function (l) { return l.length > 0; });
  }

  function detectDelim(line) {
    var c = { ";": 0, ",": 0, "\t": 0 };
    for (var i = 0; i < line.length; i++) if (c[line[i]] !== undefined) c[line[i]]++;
    var best = ";";
    if (c[","] > c[best]) best = ",";
    if (c["\t"] > c[best]) best = "\t";
    return best;
  }

  function splitRow(line, d) {
    var out = [], cur = "", q = false;
    for (var i = 0; i < line.length; i++) {
      var ch = line[i];
      if (ch === '"') { q = !q; continue; }
      if (ch === d && !q) { out.push(cur); cur = ""; continue; }
      cur += ch;
    }
    out.push(cur);
    return out.map(function (x) { return x.trim(); });
  }

  function hasHeader(row) {
    return row.some(function (c) { return /data|date|descri|hist|valor|montante|amount|cliente|numero|nº|fatura/i.test(c); });
  }

  function parseExtrato(text) {
    var lines = splitLines(text);
    if (!lines.length) return [];
    var d = detectDelim(lines[0]);
    var rows = lines.map(function (l) { return splitRow(l, d); });
    var idxDate = 0, idxDesc = 1, idxVal = 2;
    var start = 0;
    if (hasHeader(rows[0])) {
      start = 1;
      rows[0].forEach(function (c, i) {
        var n = norm(c);
        if (/data|date/.test(n)) idxDate = i;
        else if (/descri|hist|memo|detalhe|narrativa/.test(n)) idxDesc = i;
        else if (/valor|montante|amount|quantia/.test(n)) idxVal = i;
      });
    }
    var out = [];
    for (var r = start; r < rows.length; r++) {
      var row = rows[r];
      var val = parseAmount(row[idxVal]);
      var dt = parseDate(row[idxDate]);
      if (isNaN(val) || !dt) continue;
      out.push({ i: out.length + 1, date: dt, desc: row[idxDesc] || "", val: val });
    }
    return out;
  }

  function parseFaturas(text) {
    var lines = splitLines(text);
    if (!lines.length) return [];
    var d = detectDelim(lines[0]);
    var rows = lines.map(function (l) { return splitRow(l, d); });
    var idxNum = 0, idxCli = 1, idxDate = 2, idxVal = 3;
    var start = 0;
    if (hasHeader(rows[0])) {
      start = 1;
      rows[0].forEach(function (c, i) {
        var n = norm(c);
        if (/numero|num|nº|fatura|invoice|id/.test(n)) idxNum = i;
        else if (/cliente|client|nome|entidade|fornecedor/.test(n)) idxCli = i;
        else if (/data|date|venc/.test(n)) idxDate = i;
        else if (/valor|montante|amount|total/.test(n)) idxVal = i;
      });
    }
    var out = [];
    for (var r = start; r < rows.length; r++) {
      var row = rows[r];
      var val = parseAmount(row[idxVal]);
      var dt = parseDate(row[idxDate]);
      if (isNaN(val) || !dt) continue;
      out.push({ i: out.length + 1, num: row[idxNum] || ("F" + (out.length + 1)), client: row[idxCli] || "", date: dt, val: Math.abs(val) });
    }
    return out;
  }

  function nameSim(a, b) {
    var ta = tokens(a), tb = tokens(b);
    if (!ta.length || !tb.length) return 0;
    var setB = {}; tb.forEach(function (t) { setB[t] = 1; });
    var inter = ta.filter(function (t) { return setB[t]; }).length;
    var uni = {};
    ta.concat(tb).forEach(function (t) { uni[t] = 1; });
    var jac = inter / Object.keys(uni).length;
    var na = ta.join(" "), nb = tb.join(" "), sub = 0;
    if (na && nb && (na.indexOf(nb) > -1 || nb.indexOf(na) > -1)) sub = 1;
    return Math.min(1, jac + sub * 0.25);
  }

  function days(a, b) { return Math.abs(a - b) / 86400000; }

  function fmt(n) {
    return n.toLocaleString("pt-PT", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
  }
  function fdate(d) {
    if (!d) return "";
    return String(d.getDate()).padStart(2, "0") + "/" + String(d.getMonth() + 1).padStart(2, "0") + "/" + d.getFullYear();
  }

  var state = { rows: [], filter: "all" };

  function conciliar() {
    var st = parseExtrato($("ta-extrato").value).filter(function (x) { return x.val < 0; });
    var ft = parseFaturas($("ta-faturas").value);
    st.forEach(function (s) { s.abs = Math.abs(s.val); });

    var pairs = [];
    st.forEach(function (s) {
      ft.forEach(function (f) {
        var dv = Math.abs(s.abs - f.val);
        if (dv > 0.02) return;
        var dd = days(s.date, f.date);
        var dScore = dd <= 45 ? 25 * (1 - dd / 45) : 0;
        var nSim = nameSim(s.desc, f.client);
        var score = Math.round(50 + dScore + nSim * 25);
        pairs.push({ s: s, f: f, score: score, dd: Math.round(dd), nSim: nSim, dv: dv });
      });
    });
    pairs.sort(function (a, b) { return b.score - a.score || a.dd - b.dd; });

    var usedS = {}, usedF = {};
    pairs.forEach(function (p) {
      if (usedS[p.s.i] || usedF[p.f.i]) return;
      usedS[p.s.i] = p; usedF[p.f.i] = p;
    });

    var rows = [];
    st.forEach(function (s) {
      var p = usedS[s.i];
      if (p && p.score >= 82) {
        rows.push({ state: "ok", s: s, f: p.f, score: p.score, why: why(p) });
      } else if (p && p.score >= 55) {
        rows.push({ state: "warn", s: s, f: p.f, score: p.score, why: why(p) });
      } else {
        rows.push({ state: "bad", s: s, f: p ? p.f : null, score: p ? p.score : 0, why: "valor não encontrado em nenhuma fatura" });
      }
    });
    ft.forEach(function (f) {
      if (!usedF[f.i]) rows.push({ state: "info", s: null, f: f, score: 0, why: "fatura sem pagamento correspondente" });
    });

    var order = { bad: 0, warn: 1, ok: 2, info: 3 };
    rows.sort(function (a, b) { return order[a.state] - order[b.state]; });

    state.rows = rows;
    render();
  }

  function why(p) {
    var parts = ["valor exato"];
    parts.push(p.dd <= 45 ? "data " + p.dd + " d" : "data fora da janela");
    parts.push(p.nSim >= 0.6 ? "nome semelhante" : p.nSim > 0 ? "nome parcial" : "nome diferente");
    return parts.join(" · ");
  }

  function render() {
    var rows = state.rows;
    var c = { ok: 0, warn: 0, bad: 0, info: 0 };
    rows.forEach(function (r) { c[r.state]++; });
    $("kpis").innerHTML =
      kpi("ok", c.ok, "Conciliadas") +
      kpi("warn", c.warn, "Incertas (revisão)") +
      kpi("bad", c.bad, "Sem fatura") +
      kpi("info", c.info, "Faturas sem pagamento") +
      kpi("", rows.length, "Linhas analisadas");
    var labels = { all: "Todas", ok: "Conciliadas", warn: "Incertas", bad: "Sem fatura", info: "Faturas sem pagamento" };
    $("filters").innerHTML = Object.keys(labels).map(function (k) {
      return '<button data-f="' + k + '" class="' + (state.filter === k ? "on" : "") + '">' + labels[k] + (k === "all" ? " (" + rows.length + ")" : " (" + c[k] + ")") + "</button>";
    }).join("");
    Array.prototype.forEach.call($("filters").querySelectorAll("button"), function (b) {
      b.onclick = function () { state.filter = b.getAttribute("data-f"); render(); };
    });

    var pill = { ok: ["ok", "Conciliada"], warn: ["warn", "Incerta"], bad: ["bad", "Sem fatura"], info: ["info", "Fatura sem pagamento"] };
    var body = rows.filter(function (r) { return state.filter === "all" || r.state === state.filter; }).map(function (r) {
      var s = r.s, f = r.f;
      var ext = s ? fdate(s.date) + " · " + s.desc : "—";
      var val = s ? s.abs : f.val;
      var fat = f ? f.num + " · " + f.client + " · " + fdate(f.date) : "—";
      var sc = r.score ? '<div class="bar"><i style="width:' + r.score + '%"></i></div><span class="muted">' + r.score + "/100</span>" : '<span class="muted">—</span>';
      return "<tr><td><span class=\"pill " + pill[r.state][0] + "\">" + pill[r.state][1] + "</span></td><td>" + esc(ext) + "</td><td class=\"num\">" + fmt(val) + "</td><td>" + esc(fat) + "</td><td>" + sc + "</td><td class=\"muted\">" + esc(r.why) + "</td></tr>";
    }).join("");
    $("tbody").innerHTML = body || '<tr><td colspan="6" class="muted">Nada nesta categoria.</td></tr>';
    $("results").classList.remove("hidden");
  }

  function kpi(cls, n, label) {
    return '<div class="kpi ' + cls + '"><b>' + n + '</b><span>' + label + "</span></div>";
  }
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }

  function gerarEmail() {
    var faltam = state.rows.filter(function (r) { return r.state === "bad" && r.s; });
    if (!faltam.length) { $("emailbox").textContent = "Não há pagamentos sem fatura — nada a pedir."; $("emailbox").style.display = "block"; return; }
    var linhas = faltam.map(function (r) {
      return "- " + fdate(r.s.date) + " — " + fmt(r.s.abs) + " — " + r.s.desc;
    }).join("\n");
    var total = faltam.reduce(function (a, r) { return a + r.s.abs; }, 0);
    var txt = "Assunto: Documentos em falta — conciliação de dezembro\n\n" +
      "Bom dia,\n\n" +
      "No âmbito da conciliação do extrato com as faturas, encontrámos " + faltam.length +
      " pagamento(s) sem documento associado (total " + fmt(total) + "):\n\n" + linhas + "\n\n" +
      "Podem enviar-nos as faturas/recibos correspondentes em resposta a este e-mail? Assim que chegarem, associamos ao pagamento e fechamos a conciliação.\n\n" +
      "Com os melhores cumprimentos,\n[Gabinete]";
    $("emailbox").textContent = txt;
    $("emailbox").style.display = "block";
  }

  function exportarCSV() {
    var head = "estado;data_extrato;descricao;valor;fatura;cliente;data_fatura;score;motivo\n";
    var lines = state.rows.map(function (r) {
      var s = r.s, f = r.f;
      return [r.state, s ? fdate(s.date) : "", s ? s.desc : "", (s ? s.abs : f.val).toFixed(2).replace(".", ","),
        f ? f.num : "", f ? f.client : "", f ? fdate(f.date) : "", r.score, r.why]
        .map(function (x) { return '"' + String(x).replace(/"/g, '""') + '"'; }).join(";");
    }).join("\n");
    var blob = new Blob([head + lines], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "conciliacao.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }

  function init() {
    $("btn-sample").onclick = function () {
      $("ta-extrato").value = SAMPLE_EXTRATO;
      $("ta-faturas").value = SAMPLE_FATURAS;
      conciliar();
    };
    $("btn-clear").onclick = function () {
      $("ta-extrato").value = ""; $("ta-faturas").value = "";
      $("results").classList.add("hidden"); $("emailbox").style.display = "none";
    };
    $("btn-run").onclick = conciliar;
    $("btn-email").onclick = gerarEmail;
    $("btn-csv").onclick = exportarCSV;
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
