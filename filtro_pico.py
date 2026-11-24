# -*- coding: utf-8 -*-
"""Filtro de Pico — Metragem (BMS).

Lê o relatório de metragem do mês (.xlsx) DENTRO do navegador (nada é enviado
para o servidor) e devolve uma linha por estudo + área, com a maior Qtd. que
aquele par atingiu no período. Regra:
  1. agrupa por Estudo e pelo código da área (número no fim da temperatura);
  2. pico = maior Qtd. do par em qualquer dia (não é soma nem média);
  3. fica a linha do dia do pico, com as 10 colunas originais intactas
     (empate de dia: fica a de maior metragem).
"""

HTML = r'''<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"></script><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;650&display=swap"><style>
  :root{
    color-scheme: light;
    --paper:transparent;  --card:#FFFFFF;     --sunk:#F3F4F6;
    --ink:#141414;        --ink-2:#4B5563;    --ink-3:#9CA3AF;
    --line:#E2E4E8;       --line-2:#C9CDD4;
    --accent:#F28C1B;     --accent-soft:#FFF1DF;  --accent-ink:#111111;
    --pico:#D97706;       --pico-soft:#FFF1DF;
    --ok:#1E6E48;         --ok-soft:#E3F2EA;
    --alerta:#8A6100;     --alerta-soft:#FBF1D9;
    --frio:#2B6E9E;       --frio-soft:#E6F1F8;
    --clima:#8A6100;      --clima-soft:#FBF1D9;
    --nc:#9C3232;         --nc-soft:#FBE9E9;
    --sem:#5A6270;        --sem-soft:#EDEFF3;
    --shadow:0 1px 2px rgba(0,0,0,.05), 0 4px 14px rgba(0,0,0,.05);
  }
  [hidden]{ display:none !important; }
  *{ box-sizing:border-box; }
  body{
    margin:0; background:transparent; color:var(--ink);
    font-family:'Inter','Segoe UI',system-ui,-apple-system,sans-serif;
    font-size:15px; line-height:1.55;
  }
  .wrap{ max-width:940px; margin:0 auto; padding-inline:4px; padding-block:6px 40px; }
  h1{ font-size:27px; line-height:1.15; margin:0 0 5px; font-weight:650; letter-spacing:-.015em; text-wrap:balance; }
  .sub{ margin:0 0 24px; color:var(--ink-2); font-size:15px; max-width:62ch; }
  .mono{ font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-variant-numeric:tabular-nums; }

  /* ---- drop zone ---- */
  .drop{
    position:relative; border:2px dashed var(--line-2); border-radius:14px; background:var(--card);
    padding:30px 20px; text-align:center; transition:border-color .15s, background .15s;
  }
  .drop.over{ border-color:var(--accent); background:var(--accent-soft); }
  .drop.busy{ opacity:.65; pointer-events:none; }
  .drop input[type=file]{ position:absolute; inset:0; opacity:0; cursor:pointer; }
  .drop-icon{ font-size:27px; line-height:1; }
  .drop b{ display:block; margin-top:9px; font-size:16.5px; font-weight:620; }
  .drop span{ display:block; margin-top:3px; color:var(--ink-2); font-size:13.5px; }
  .btn{
    font:inherit; font-weight:620; font-size:15px; border-radius:10px; padding:11px 20px;
    border:1px solid transparent; cursor:pointer; display:inline-flex; align-items:center;
    justify-content:center; gap:8px;
  }
  .btn-primary{ background:var(--accent); color:var(--accent-ink); }
  .btn-primary:disabled{ opacity:.5; cursor:default; }
  .btn-soft{ background:var(--sunk); color:var(--ink); border-color:var(--line); }
  .btn:focus-visible{ outline:2px solid var(--accent); outline-offset:2px; }

  /* ---- blocks ---- */
  .card{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px; box-shadow:var(--shadow); }
  .eyebrow{ font-size:11px; font-weight:680; letter-spacing:.09em; text-transform:uppercase; color:var(--ink-3); margin:0 0 9px; }
  .stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(132px,1fr)); gap:1px; background:var(--line);
    border:1px solid var(--line); border-radius:12px; overflow:hidden; }
  .stat{ background:var(--card); padding:13px 15px; }
  .stat .n{ font-size:25px; font-weight:600; line-height:1.1; letter-spacing:-.02em; }
  .stat .l{ font-size:11.5px; color:var(--ink-2); margin-top:2px; }
  .stat.hl .n{ color:var(--pico); }

  .checks{ display:flex; flex-direction:column; gap:7px; margin:0; padding:0; list-style:none; }
  .checks li{ display:flex; gap:9px; align-items:flex-start; font-size:14px; }
  .checks .mk{ flex:0 0 auto; width:18px; height:18px; border-radius:50%; display:flex; align-items:center;
    justify-content:center; font-size:11px; margin-top:2px; }
  .mk.y{ background:var(--ok-soft); color:var(--ok); }
  .mk.n{ background:var(--nc-soft); color:var(--nc); }
  .mk.w{ background:var(--alerta-soft); color:var(--alerta); }

  .note{ border-left:3px solid var(--alerta); background:var(--alerta-soft); color:var(--ink);
    padding:12px 14px; border-radius:0 10px 10px 0; font-size:14px; }
  .note b{ display:block; margin-bottom:3px; }
  .note ul{ margin:6px 0 0; padding-left:18px; }
  .erro{ border-left-color:var(--nc); background:var(--nc-soft); }

  /* ---- table ---- */
  .tbl-wrap{ overflow-x:auto; border:1px solid var(--line); border-radius:12px; background:var(--card); }
  table{ border-collapse:collapse; width:100%; font-size:13px; }
  th{ text-align:left; font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--ink-3);
    font-weight:650; padding:10px 12px; background:var(--sunk); white-space:nowrap;
    position:sticky; top:0; border-bottom:1px solid var(--line); }
  td{ padding:9px 12px; border-bottom:1px solid var(--line); vertical-align:middle; white-space:nowrap; }
  tr:last-child td{ border-bottom:none; }
  td.est{ font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-size:12.5px; }
  td.pico{ text-align:center; font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-variant-numeric:tabular-nums;
    font-weight:650; font-size:14.5px; color:var(--pico); }
  td.num{ text-align:right; font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-variant-numeric:tabular-nums; }
  .chip{ display:inline-flex; align-items:center; gap:6px; font-size:11.5px; font-weight:600;
    padding:3px 9px; border-radius:999px; white-space:nowrap; }
  .chip .cod{ font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; opacity:.75; }
  .c101{ background:var(--frio-soft); color:var(--frio); }
  .c102{ background:var(--clima-soft); color:var(--clima); }
  .c106,.c107{ background:var(--nc-soft); color:var(--nc); }
  .c104,.c110{ background:var(--sem-soft); color:var(--sem); }
  .cod-x{ background:var(--sunk); color:var(--ink-2); }

  .rule{ display:grid; gap:10px; }
  .rule-step{ display:grid; grid-template-columns:22px 1fr; gap:11px; align-items:start; font-size:14px; }
  .rule-step .k{ font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-size:12px; font-weight:650;
    color:var(--accent); background:var(--accent-soft); border-radius:6px; text-align:center; padding:1px 0; }
  .rule-step em{ font-style:normal; color:var(--ink-2); }

  .exemplo{ background:var(--sunk); border-radius:10px; padding:12px 14px; font-size:13.5px; }
  .exemplo .tag{ font-size:10.5px; font-weight:680; letter-spacing:.08em; text-transform:uppercase;
    color:var(--ink-3); display:block; margin-bottom:7px; }
  .exemplo .ln{ display:flex; justify-content:space-between; gap:12px; padding:3px 0; align-items:center; }
  .exemplo .ln.win{ font-weight:650; }
  .exemplo .ln.win .v{ color:var(--pico); }
  .exemplo .v{ font-family:ui-monospace,'SF Mono',Menlo,Consolas,monospace; font-variant-numeric:tabular-nums; }
  .exemplo .fade{ opacity:.5; }

  .stack{ display:flex; flex-direction:column; gap:20px; }
  .row{ display:flex; gap:10px; flex-wrap:wrap; align-items:center; }
  .foot{ margin-top:30px; padding-top:18px; border-top:1px solid var(--line); color:var(--ink-3); font-size:12.5px; }
  .more{ padding:10px 14px; font-size:12.5px; color:var(--ink-2); background:var(--sunk); border-top:1px solid var(--line); }
  @media (prefers-reduced-motion: reduce){ *{ transition:none !important; } }

  .btn-primary:hover:not(:disabled){ background:#141414; color:#F28C1B; }
  .btn-soft:hover{ background:#141414; color:#F28C1B; border-color:#141414; }
  .drop:hover{ border-color:var(--accent); }
</style></head><body>
<div class="wrap">
  <div class="stack">

    <div class="drop" id="drop">
      <input type="file" id="file" accept=".xlsx,.xlsm,.xls" aria-label="Escolher a planilha de metragem">
      <div class="drop-icon" aria-hidden="true">📄</div>
      <b id="dropTitle">Arraste o relatório aqui, ou toque para escolher</b>
      <span id="dropSub">Arquivo .xlsx do relatório de metragem, com as colunas Estudo, Qtd., Temp. e Metragem</span>
    </div>

    <div id="erro" hidden></div>

    <!-- resultado -->
    <div id="saida" hidden class="stack">
      <div>
        <p class="eyebrow" id="periodoLbl">Resultado</p>
        <div class="stats" id="stats"></div>
      </div>

      <div class="row">
        <button class="btn btn-primary" id="baixar">Baixar planilha filtrada</button>
        <button class="btn btn-soft" id="outra">Filtrar outro mês</button>
      </div>
      <p id="dlNota" class="sub" style="margin:-10px 0 0; font-size:13px;" hidden></p>

      <div class="card">
        <p class="eyebrow">Conferência</p>
        <ul class="checks" id="checks"></ul>
      </div>

      <div id="avisos"></div>

      <div>
        <p class="eyebrow">Prévia — maiores picos do mês</p>
        <div class="tbl-wrap">
          <table>
            <thead><tr>
              <th>Estudo</th><th>Área</th><th style="text-align:center">Pico</th>
              <th>Data</th><th style="text-align:right">Metragem</th>
            </tr></thead>
            <tbody id="prev"></tbody>
          </table>
          <div class="more" id="maisLinhas"></div>
        </div>
      </div>
    </div>

    <!-- explicação, visível desde o início -->
    <div id="explica" class="stack">
      <div class="card">
        <p class="eyebrow">A regra que ele aplica</p>
        <div class="rule">
          <div class="rule-step"><span class="k">1</span><div>Agrupa por <strong>estudo</strong> e por <strong>código da área</strong> —
            o número no fim da temperatura. <em>Dois nomes com o mesmo código são o mesmo lugar:
            <span class="mono">CAMARA FRIA 2 A 8ºC -101</span> e <span class="mono">CAMARA FRIA 2-8 -101</span>.
            Agrupar pelo texto partiria o pico entre os dois nomes.</em></div></div>
          <div class="rule-step"><span class="k">2</span><div>O <strong>pico</strong> é a maior Qtd. que esse par atingiu
            em qualquer dia do período. <em>Não é soma nem média.</em></div></div>
          <div class="rule-step"><span class="k">3</span><div>Fica a <strong>linha do dia do pico</strong>, com as dez colunas
            originais intactas. <em>Havendo empate de dias, fica a de maior metragem.</em></div></div>
        </div>
      </div>

      <div class="card">
        <p class="eyebrow">Como o pico é escolhido</p>
        <div class="exemplo">
          <span class="tag">Exemplo ilustrativo — um estudo na área climatizada</span>
          <div class="ln fade"><span class="mono">22/08</span><span class="v">3 unidades</span></div>
          <div class="ln fade"><span class="mono">05/09</span><span class="v">6 unidades</span></div>
          <div class="ln win"><span class="mono">16/09</span><span class="v">11 unidades ← pico</span></div>
          <div class="ln fade"><span class="mono">21/09</span><span class="v">4 unidades</span></div>
          <div class="ln" style="border-top:1px solid var(--line-2); margin-top:7px; padding-top:9px;">
            <span>Vai para a planilha</span>
            <span class="v" style="color:var(--pico); font-weight:650;">11, do dia 16/09</span></div>
        </div>
      </div>

      <div class="card">
        <p class="eyebrow">As áreas que ele reconhece</p>
        <div class="row" style="gap:7px;">
          <span class="chip c101"><span class="cod">-101</span> Câmara fria 2 a 8 ºC</span>
          <span class="chip c102"><span class="cod">-102</span> Área climatizada 15 a 25 ºC</span>
          <span class="chip c106"><span class="cod">-106</span> Não conforme 15-25 ºC</span>
          <span class="chip c107"><span class="cod">-107</span> Não conforme 2-8 ºC</span>
          <span class="chip c104"><span class="cod">-104</span> Não conforme sem controle</span>
          <span class="chip c110"><span class="cod">-110</span> Ativo sem controle</span>
        </div>
        <p class="sub" style="margin:13px 0 0; font-size:13.5px;">Um código novo que apareça no relatório é tratado
          do mesmo jeito — ele não depende dessa lista, só usa o número que vier escrito.</p>
      </div>
    </div>
  </div>

  <p class="foot">O arquivo é processado no seu navegador e nenhuma linha é enviada para fora.
    A planilha que sai tem as mesmas dez colunas da original, sem nada recalculado: cada linha
    é uma linha que existe no seu relatório.</p>
</div>
<script>
(function(){
  'use strict';

  var AREAS = {
    '101': ['Câmara fria 2 a 8 ºC', 'c101'],
    '102': ['Área climatizada 15 a 25 ºC', 'c102'],
    '104': ['Não conforme sem controle', 'c104'],
    '106': ['Não conforme 15-25 ºC', 'c106'],
    '107': ['Não conforme 2-8 ºC', 'c107'],
    '110': ['Ativo sem controle', 'c110']
  };

  var $ = function(id){ return document.getElementById(id); };
  var drop = $('drop'), fileInput = $('file');
  var ultimo = null;   // {nome, linhas, cabec}

  function texto(v){ return v === undefined || v === null ? '' : String(v).trim(); }

  // "1,3800" -> 1.38 ; "1.234,56" -> 1234.56 ; 1.38 -> 1.38
  function numero(v){
    if(v === undefined || v === null || v === '') return 0;
    if(typeof v === 'number') return v;
    var s = String(v).trim();
    if(s.indexOf(',') > -1) s = s.replace(/\./g, '').replace(',', '.');
    var n = parseFloat(s);
    return isNaN(n) ? 0 : n;
  }

  function inteiro(v){ return Math.round(numero(v)); }

  // O código da área é o número no fim do texto da temperatura.
  function codigoArea(temp){
    var m = /-(\d+)\s*$/.exec(texto(temp));
    return m ? m[1] : texto(temp);
  }

  function chip(temp){
    var cod = codigoArea(temp);
    var a = AREAS[cod];
    var nome = a ? a[0] : texto(temp).replace(/\s*-\d+\s*$/, '');
    var cls = a ? a[1] : 'cod-x';
    return '<span class="chip ' + cls + '"><span class="cod">-' + esc(cod) + '</span> ' + esc(nome) + '</span>';
  }

  function esc(s){
    return String(s).replace(/[&<>"']/g, function(c){
      return ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' })[c];
    });
  }

  function mostrarErro(titulo, detalhe){
    var box = $('erro');
    box.hidden = false;
    box.innerHTML = '<div class="note erro"><b>' + esc(titulo) + '</b>' + esc(detalhe) + '</div>';
    $('saida').hidden = true;
    $('explica').hidden = false;
  }

  function limparErro(){ $('erro').hidden = true; $('erro').innerHTML = ''; }

  // ---------- o filtro ----------
  function filtrar(linhas){
    var grupos = Object.create(null);
    var ordem = [];
    for(var i = 0; i < linhas.length; i++){
      var r = linhas[i];
      if(!texto(r[5])) continue;
      var k = texto(r[5]) + '\u0000' + codigoArea(r[7]);
      if(!grupos[k]){ grupos[k] = []; ordem.push(k); }
      grupos[k].push(r);
    }
    ordem.sort();

    var saida = [], empates = 0, totalQtd = 0, totalMetr = 0;
    for(var j = 0; j < ordem.length; j++){
      var grp = grupos[ordem[j]];
      var pico = 0, g;
      for(g = 0; g < grp.length; g++) pico = Math.max(pico, inteiro(grp[g][6]));
      var cand = [];
      for(g = 0; g < grp.length; g++) if(inteiro(grp[g][6]) === pico) cand.push(grp[g]);
      var metrs = {};
      for(g = 0; g < cand.length; g++) metrs[numero(cand[g][9]).toFixed(4)] = 1;
      if(Object.keys(metrs).length > 1) empates++;
      var melhor = cand[0];
      for(g = 1; g < cand.length; g++) if(numero(cand[g][9]) > numero(melhor[9])) melhor = cand[g];
      saida.push(melhor);
      totalQtd += pico;
      totalMetr += numero(melhor[9]);
    }
    return { linhas: saida, empates: empates, totalQtd: totalQtd, totalMetr: totalMetr, grupos: grupos };
  }

  // ---------- conferência, feita sobre o resultado ----------
  function conferir(base, res){
    var grupos = res.grupos, saida = res.linhas;
    var picoOk = 0, existeOk = 0, chaves = {}, dup = 0;
    for(var i = 0; i < saida.length; i++){
      var r = saida[i];
      var k = texto(r[5]) + '\u0000' + codigoArea(r[7]);
      if(chaves[k]) dup++; chaves[k] = 1;
      var grp = grupos[k], maxq = 0, achou = false;
      for(var g = 0; g < grp.length; g++){
        maxq = Math.max(maxq, inteiro(grp[g][6]));
        if(grp[g] === r) achou = true;
      }
      if(inteiro(r[6]) === maxq) picoOk++;
      if(achou) existeOk++;
    }
    return { picoOk: picoOk, existeOk: existeOk, dup: dup, total: saida.length };
  }

  // áreas que vieram com mais de um nome — o detalhe que mais muda o resultado
  function nomesPorCodigo(linhas){
    var mapa = Object.create(null);
    for(var i = 0; i < linhas.length; i++){
      var t = texto(linhas[i][7]);
      if(!t) continue;
      var c = codigoArea(t);
      if(!mapa[c]) mapa[c] = {};
      mapa[c][t] = 1;
    }
    var repetidos = [];
    for(var c2 in mapa){
      var ns = Object.keys(mapa[c2]);
      if(ns.length > 1) repetidos.push({ cod: c2, nomes: ns });
    }
    return repetidos;
  }

  // ---------- ler o arquivo ----------
  function lerArquivo(file){
    limparErro();
    drop.classList.add('busy');
    $('dropTitle').textContent = 'Lendo ' + file.name + '…';
    $('dropSub').textContent = 'Um instante';

    var reader = new FileReader();
    reader.onerror = function(){
      drop.classList.remove('busy'); resetDrop();
      mostrarErro('Não consegui abrir o arquivo.', ' Tente salvá-lo de novo como .xlsx e mandar outra vez.');
    };
    reader.onload = function(ev){
      try{
        var wb = XLSX.read(new Uint8Array(ev.target.result), { type:'array' });
        var ws = wb.Sheets[wb.SheetNames[0]];
        var linhas = XLSX.utils.sheet_to_json(ws, { header:1, raw:false, defval:'' });
        processar(file.name, linhas);
      }catch(e){
        mostrarErro('Esse arquivo não parece um relatório de metragem.',
          ' Abri o arquivo mas não achei as colunas esperadas. Mande o .xlsx do relatório, sem alterações.');
      }
      drop.classList.remove('busy');
      resetDrop();
    };
    reader.readAsArrayBuffer(file);
  }

  function resetDrop(){
    $('dropTitle').textContent = 'Arraste o relatório aqui, ou toque para escolher';
    $('dropSub').textContent = 'Arquivo .xlsx do relatório de metragem, com as colunas Estudo, Qtd., Temp. e Metragem';
  }

  function processar(nomeArquivo, todas){
    if(!todas.length){
      return mostrarErro('A planilha está vazia.', ' Não encontrei nenhuma linha nela.');
    }
    var cabec = todas[0].map(texto);
    var esperadas = ['estudo', 'qtd', 'temp', 'metragem'];
    var achadas = cabec.join(' | ').toLowerCase();
    for(var e = 0; e < esperadas.length; e++){
      if(achadas.indexOf(esperadas[e]) === -1){
        return mostrarErro('Faltam colunas nessa planilha.',
          ' Esperava encontrar Estudo, Qtd., Temp. e Metragem no cabeçalho, e achei: ' + cabec.join(', ') + '.');
      }
    }

    var base = [];
    for(var i = 1; i < todas.length; i++){
      if(texto(todas[i][5])) base.push(todas[i]);
    }
    if(!base.length){
      return mostrarErro('Não achei linhas de dados.', ' O cabeçalho está lá, mas a coluna Estudo veio vazia.');
    }

    var res = filtrar(base);
    var conf = conferir(base, res);
    var repetidos = nomesPorCodigo(base);
    var estudos = {};
    for(var s = 0; s < res.linhas.length; s++) estudos[texto(res.linhas[s][5])] = 1;

    ultimo = {
      nomeOriginal: nomeArquivo,
      cabec: cabec,
      linhas: res.linhas,
      competencia: texto(base[0][1]),
      periodo: texto(base[0][2])
    };

    render(base, res, conf, repetidos, Object.keys(estudos).length);
  }

  function render(base, res, conf, repetidos, nEstudos){
    $('explica').hidden = true;
    $('saida').hidden = false;

    $('periodoLbl').textContent = ultimo.competencia
      ? ('Competência ' + ultimo.competencia + (ultimo.periodo ? ' · ' + ultimo.periodo : ''))
      : 'Resultado';

    $('stats').innerHTML =
      bloco(base.length.toLocaleString('pt-BR'), 'linhas lidas') +
      bloco(res.linhas.length.toLocaleString('pt-BR'), 'linhas no resultado', true) +
      bloco(nEstudos.toLocaleString('pt-BR'), 'estudos') +
      bloco(res.totalQtd.toLocaleString('pt-BR'), 'soma dos picos') +
      bloco(res.totalMetr.toLocaleString('pt-BR', {minimumFractionDigits:2, maximumFractionDigits:2}), 'metragem total');

    var ck = [];
    ck.push(check(conf.picoOk === conf.total,
      'Todas as ' + conf.total + ' linhas trazem a maior Qtd. do período',
      conf.picoOk + ' de ' + conf.total + ' linhas com a maior Qtd.'));
    ck.push(check(conf.existeOk === conf.total,
      'Nenhum número foi recalculado — cada linha existe no seu relatório',
      conf.existeOk + ' de ' + conf.total + ' linhas vieram inteiras da origem'));
    ck.push(check(conf.dup === 0,
      'Nenhum estudo aparece duas vezes na mesma área',
      conf.dup + ' par(es) repetido(s)'));
    $('checks').innerHTML = ck.join('');

    var avisos = [];
    if(repetidos.length){
      var itens = repetidos.map(function(r){
        return '<li><span class="mono">-' + esc(r.cod) + '</span>: ' +
          r.nomes.map(function(n){ return esc(n.replace(/\s*-\d+\s*$/, '')); }).join(' · ') + '</li>';
      }).join('');
      avisos.push('<div class="note"><b>Áreas que vieram com mais de um nome</b>' +
        'Tratei cada uma como um lugar só, pelo código. Se fossem contadas pelo texto, ' +
        'o pico desses estudos sairia partido entre os dois nomes.<ul>' + itens + '</ul></div>');
    }
    if(res.empates){
      avisos.push('<div class="note"><b>' + res.empates + ' par(es) com empate de dia</b>' +
        'Nesses, o pico se repete em mais de um dia e a metragem muda entre eles. ' +
        'Fiquei com a maior metragem.</div>');
    }
    $('avisos').innerHTML = avisos.join('');

    var ord = res.linhas.slice().sort(function(a, b){ return inteiro(b[6]) - inteiro(a[6]); });
    var mostrar = ord.slice(0, 12);
    $('prev').innerHTML = mostrar.map(function(r){
      return '<tr>' +
        '<td class="est">' + esc(texto(r[5])) + '</td>' +
        '<td>' + chip(r[7]) + '</td>' +
        '<td class="pico">' + inteiro(r[6]) + '</td>' +
        '<td class="num">' + esc(texto(r[3])) + '</td>' +
        '<td class="num">' + esc(texto(r[9])) + '</td>' +
        '</tr>';
    }).join('');
    $('maisLinhas').textContent = res.linhas.length > mostrar.length
      ? ('Mostrando as ' + mostrar.length + ' maiores. As ' + res.linhas.length + ' estão na planilha.')
      : ('Todas as ' + res.linhas.length + ' linhas estão aí.');

    $('saida').scrollIntoView({ behavior:'smooth', block:'start' });
  }

  function bloco(n, l, hl){
    return '<div class="stat' + (hl ? ' hl' : '') + '"><div class="n mono">' + esc(n) +
      '</div><div class="l">' + esc(l) + '</div></div>';
  }
  function check(ok, bom, ruim){
    return '<li><span class="mk ' + (ok ? 'y' : 'n') + '">' + (ok ? '✓' : '!') + '</span><span>' +
      esc(ok ? bom : ruim) + '</span></li>';
  }

  // ---------- montar e entregar o .xlsx ----------
  function nomeSaida(){
    var comp = (ultimo.competencia || '').replace(/[\/\\]/g, '-').replace(/\s+/g, '');
    return comp ? ('METRAGEM ' + comp + ' - PICO.xlsx') : 'METRAGEM - PICO.xlsx';
  }

  function montarWorkbook(){
    var dados = [ultimo.cabec].concat(ultimo.linhas.map(function(r){
      var linha = r.slice(0, ultimo.cabec.length);
      for(var i = 0; i < ultimo.cabec.length; i++) if(linha[i] === undefined) linha[i] = '';
      linha[6] = inteiro(r[6]);          // a Qtd. sai como número, para somar direto no Excel
      return linha;
    }));
    var ws = XLSX.utils.aoa_to_sheet(dados);
    ws['!cols'] = [{wch:8},{wch:14},{wch:30},{wch:12},{wch:32},{wch:26},{wch:7},{wch:44},{wch:34},{wch:11}];
    ws['!freeze'] = { xSplit:0, ySplit:1 };
    ws['!autofilter'] = { ref: XLSX.utils.encode_range({ s:{r:0,c:0}, e:{r:dados.length-1, c:ultimo.cabec.length-1} }) };
    var wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'PICO');
    return wb;
  }

  $('baixar').addEventListener('click', function(){
    if(!ultimo) return;
    var btn = $('baixar');
    var antes = btn.textContent;
    var n = $('dlNota');
    btn.disabled = true; btn.textContent = 'Preparando…';
    try{
      var wb = montarWorkbook();
      var saida = XLSX.write(wb, { bookType:'xlsx', type:'array' });
      var blob = new Blob([saida], { type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = nomeSaida();
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function(){ URL.revokeObjectURL(url); }, 2000);
      n.hidden = false;
      n.textContent = 'Planilha gerada: ' + nomeSaida();
    }catch(e){
      n.hidden = false;
      n.textContent = 'Não consegui montar a planilha de saída. Tente de novo.';
    }
    btn.disabled = false; btn.textContent = antes;
  });

  $('outra').addEventListener('click', function(){
    ultimo = null;
    $('saida').hidden = true;
    $('explica').hidden = false;
    $('dlNota').hidden = true;
    limparErro();
    fileInput.value = '';
    document.querySelector('.wrap').scrollIntoView({ behavior:'smooth', block:'start' });
  });

  // ---------- entrada ----------
  fileInput.addEventListener('change', function(){
    if(fileInput.files && fileInput.files[0]) lerArquivo(fileInput.files[0]);
  });
  ['dragenter','dragover'].forEach(function(ev){
    drop.addEventListener(ev, function(e){ e.preventDefault(); drop.classList.add('over'); });
  });
  ['dragleave','drop'].forEach(function(ev){
    drop.addEventListener(ev, function(e){ e.preventDefault(); drop.classList.remove('over'); });
  });
  drop.addEventListener('drop', function(e){
    var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if(f) lerArquivo(f);
  });
})();
</script>
</body></html>
'''


def html_filtro_pico():
    return HTML
