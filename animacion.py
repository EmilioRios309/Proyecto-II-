"""Genera animacion_apd.html: simulacion animada del automata de pila (APD).
Uso: python animacion.py            (usa los ejemplos incluidos)
     python animacion.py a.c b.c    (agrega programas propios al selector)
Los movimientos se calculan con la misma gramatica y tabla LL(1) del proyecto.
"""
import json
import os
import sys

import lexer
from gramatica import TABLA, PRODUCCIONES, INICIAL, FIN, es_nt
from parser_apd import simbolo

EJEMPLOS = {
    "while (a) { ; }  (ejemplo del documento)": "int main() { while (a) { ; } }",
    "int x = 3 + 4 * 2;  (precedencia)": "int main() { int x = 3 + 4 * 2; }",
    "if / else": "int main() {\n  int a = 1;\n  if (a > 0) { a = 2; } else { a = 3; }\n}",
    "entrada.c (programa completo)": None,
}


def simular(src):
    toks, diags = lexer.analizar(src)
    if diags:
        raise ValueError("el programa tiene errores lexicos: " + "; ".join(str(d) for d in diags))
    sims = [simbolo(t) for t in toks]  # el ultimo es '$'
    pila = [INICIAL, "Z0"]  # cima al inicio
    pos = 0
    pasos = [{"regla": 0, "estado": "q_ini", "pila": ["Z0"], "pos": -1,
              "delta": "Estado inicial: pila con Z0, ningún token leído.", "pop": None, "push": 0}]
    pasos.append({"regla": 1, "estado": f"q[{sims[0]}]", "pila": list(pila), "pos": 0,
                  "delta": f"δ(q_ini, {sims[0]}, Z0) = (q[{sims[0]}], Programa Z0)", "pop": "Z0", "push": 2})
    while True:
        top, a = pila[0], sims[pos]
        if top == "Z0":
            if a != FIN:
                raise ValueError("entrada con errores sintacticos")
            pasos.append({"regla": 4, "estado": "q_f", "pila": ["Z0"], "pos": pos,
                          "delta": "δ(q[$], ε, Z0) = (q_f, Z0)  → ACEPTA", "pop": None, "push": 0})
            break
        if es_nt(top):
            idx = TABLA.get((top, a))
            if idx is None:
                raise ValueError(f"error sintactico: no hay regla para ({top}, {a})")
            rhs = list(PRODUCCIONES[idx][1])
            pila = rhs + pila[1:]
            der = " ".join(rhs) if rhs else "ε"
            pasos.append({"regla": 2, "estado": f"q[{a}]", "pila": list(pila), "pos": pos,
                          "delta": f"δ(q[{a}], ε, {top}) = (q[{a}], {der})", "pop": top, "push": len(rhs),
                          "prod": f"{top} → {der}"})
        else:
            if top != a:
                raise ValueError(f"error sintactico: se esperaba {top} y llego {a}")
            pila = pila[1:]
            pos += 1
            b = sims[pos]
            pasos.append({"regla": 3, "estado": f"q[{b}]", "pila": list(pila), "pos": pos,
                          "delta": f"δ(q[{a}], {b}, {top}) = (q[{b}], ε)", "pop": top, "push": 0})
    return [s.lexema if s.tipo != "EOF" else "$" for s in toks], sims, pasos


def construir(extra):
    progs = dict(EJEMPLOS)
    with open("entrada.c", encoding="utf-8") as f:
        progs["entrada.c (programa completo)"] = f.read()
    for ruta in extra:
        with open(ruta, encoding="utf-8") as f:
            progs[os.path.basename(ruta)] = f.read()
    datos = {}
    for nombre, src in progs.items():
        lex, sims, pasos = simular(src)
        datos[nombre] = {"src": src, "lexemas": lex, "simbolos": sims, "pasos": pasos}
    return datos


def main():
    datos = construir(sys.argv[1:])
    js = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    html = PLANTILLA.replace("/*DATOS*/", js)
    with open("animacion_apd.html", "w", encoding="utf-8") as f:
        f.write(html)
    for n, d in datos.items():
        print(f"{n}: {len(d['pasos']) - 1} movimientos")
    print("Generado animacion_apd.html")


PLANTILLA = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<title>Simulación del autómata de pila</title>
<style>
:root{--exp:#ece9fb;--exp-b:#7c6fd6;--mat:#dff3ec;--mat-b:#2e9e75;--ini:#efece6;--ini-b:#8a8577;--err:#fde3e3}
*{box-sizing:border-box}
body{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f5f6fa;color:#1d2433}
header{background:#1f4e8c;color:#fff;padding:12px 20px}
header h1{margin:0;font-size:18px} header p{margin:2px 0 0;font-size:12px;opacity:.85}
main{max-width:1100px;margin:0 auto;padding:14px 20px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px}
button,select{font:inherit;padding:6px 12px;border:1px solid #b9c2d6;background:#fff;border-radius:6px;cursor:pointer}
button:hover{background:#eef2fb} button.p{background:#1f4e8c;color:#fff;border-color:#1f4e8c}
label{font-size:13px}
.tokens{display:flex;flex-wrap:wrap;gap:4px;background:#fff;border:1px solid #d5dbe8;border-radius:8px;padding:10px;min-height:52px}
.tok{padding:4px 8px;border-radius:5px;font-family:Consolas,monospace;font-size:14px;border:1px solid #d5dbe8;background:#f1f3f9;transition:all .3s}
.tok.done{background:#d9efe6;border-color:#9ccfb9;color:#5b7f70;text-decoration:line-through}
.tok.cur{background:#ffe9a8;border-color:#e0a800;font-weight:700;transform:translateY(-3px);box-shadow:0 3px 6px #0002}
.grid{display:grid;grid-template-columns:260px 1fr;gap:14px;margin-top:12px}
.card{background:#fff;border:1px solid #d5dbe8;border-radius:8px;padding:12px}
.card h3{margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:#5b6783}
.stackbox{min-height:420px;display:flex;flex-direction:column;justify-content:flex-start}
.stack{display:flex;flex-direction:column;gap:3px}
.cima{font-size:11px;color:#c0392b;font-weight:700;height:16px}
.cell{padding:5px 10px;border-radius:5px;font-family:Consolas,monospace;font-size:14px;border:1px solid #c9d0e2;background:#f6f8fd;position:relative}
.cell.nt{background:#ece9fb;border-color:#b5acec}
.cell.t{background:#fff4d6;border-color:#e6c768}
.cell.z{background:#e5e7ee;border-color:#9aa3b8;color:#566}
.cell.top{box-shadow:0 0 0 2px #c0392b66}
.cell.push{animation:push .55s ease-out}
.cell.rest{animation:none}
@keyframes push{0%{opacity:0;transform:translateY(-26px) scale(.9);background:#c9f0dc}100%{opacity:1;transform:none}}
.ghost{animation:pop .5s ease-in forwards;pointer-events:none}
@keyframes pop{0%{opacity:1;transform:none}100%{opacity:0;transform:translateX(60px) scale(.8)}}
.info .estado{font-family:Consolas,monospace;font-size:20px;font-weight:700}
.badge{display:inline-block;padding:2px 10px;border-radius:12px;font-size:12px;font-weight:700;border:1px solid}
.badge.r0,.badge.r1,.badge.r4{background:var(--ini);border-color:var(--ini-b)}
.badge.r2{background:var(--exp);border-color:var(--exp-b)}
.badge.r3{background:var(--mat);border-color:var(--mat-b)}
.delta{font-family:Consolas,monospace;font-size:15px;margin:10px 0;padding:10px;border-radius:6px;background:#f6f8fd;border-left:4px solid #999;word-break:break-word}
.delta.r2{border-color:var(--exp-b);background:var(--exp)} .delta.r3{border-color:var(--mat-b);background:var(--mat)}
.expl{font-size:14px;line-height:1.5}
table.hist{width:100%;border-collapse:collapse;font-size:12px;font-family:Consolas,monospace}
table.hist td,table.hist th{border-bottom:1px solid #e4e8f2;padding:3px 6px;text-align:left}
.histwrap{max-height:190px;overflow:auto;margin-top:10px}
tr.cur{background:#ffe9a8} tr.r2 td:first-child{border-left:4px solid var(--exp-b)} tr.r3 td:first-child{border-left:4px solid var(--mat-b)}
pre.src{margin:0;font-size:12px;max-height:110px;overflow:auto;background:#f6f8fd;padding:8px;border-radius:6px}
.legend{font-size:12px;color:#5b6783;margin-top:8px}
</style></head><body>
<header><h1>Simulación del autómata de pila determinista (LL(1))</h1>
<p>Cada movimiento es una transición δ real calculada con la gramática y la tabla del proyecto. La cima de la pila está arriba.</p></header>
<main>
<div class="bar">
 <label>Programa: <select id="prog"></select></label>
 <button id="reset">⏮ Inicio</button><button id="prev">◀ Atrás</button>
 <button id="play" class="p">▶ Reproducir</button><button id="next">Siguiente ▶</button><button id="end">⏭ Final</button>
 <label>Velocidad <input type="range" id="vel" min="1" max="10" value="5"></label>
 <span id="cont" style="font-size:13px"></span>
</div>
<div class="tokens" id="tokens"></div>
<div class="grid">
 <div class="card stackbox"><h3>Pila</h3><div class="cima">▼ CIMA</div><div class="stack" id="stack"></div></div>
 <div>
  <div class="card info">
   <h3>Movimiento actual</h3>
   <div><span class="estado" id="estado"></span> &nbsp; <span class="badge" id="badge"></span></div>
   <div class="delta" id="delta"></div>
   <div class="expl" id="expl"></div>
   <div class="legend"><b>Morado</b>: expandir (cambia la pila, la entrada no avanza). <b>Verde</b>: emparejar (se tacha un terminal y se lee el siguiente). <b>Gris</b>: arrancar / aceptar.</div>
  </div>
  <div class="card" style="margin-top:12px"><h3>Historial</h3><div class="histwrap"><table class="hist" id="hist"></table></div></div>
  <div class="card" style="margin-top:12px"><h3>Programa fuente</h3><pre class="src" id="src"></pre></div>
 </div>
</div>
</main>
<script>
const DATOS=/*DATOS*/;
const NOMBRE_REGLA={0:"Inicio",1:"(1) Arrancar",2:"(2) Expandir",3:"(3) Emparejar",4:"(4) Aceptar"};
let D,P,i=0,timer=null,prevPila=null;
const $=id=>document.getElementById(id);
const sel=$("prog");
Object.keys(DATOS).forEach(k=>{const o=document.createElement("option");o.value=k;o.textContent=k;sel.appendChild(o)});
function cargar(){D=DATOS[sel.value];P=D.pasos;i=0;prevPila=null;parar();$("src").textContent=D.src;
 $("hist").innerHTML="";render(false)}
function esNT(s){return /^[A-Z][A-Za-z]*$/.test(s)&&s!=="Z0"&&!["ID","ENTERO","REAL","CARACTER","CADENA","PREP"].includes(s)}
function clase(s){return s==="Z0"?"z":esNT(s)?"nt":"t"}
function explica(p){
 switch(p.regla){
 case 0:return "La pila solo contiene Z0 (el fondo). Aún no se ha leído ningún token.";
 case 1:return `Se lee el primer token <b>${D.simbolos[0]}</b>, se guarda en el estado y se apila <b>Programa</b> encima de Z0.`;
 case 2:return p.push?`La cima es el no terminal <b>${p.pop}</b> y el siguiente token es <b>${D.simbolos[p.pos]}</b>. La tabla LL(1) indica la producción <b>${p.prod}</b>: se reemplaza la cima por su lado derecho. <i>No se consume entrada.</i>`
  :`La cima es <b>${p.pop}</b> y la producción aplicable es <b>${p.prod}</b>: el no terminal desaparece (se desapila) sin consumir entrada.`;
 case 3:return `La cima <b>${p.pop}</b> coincide con el token leído. Se desapila, se tacha el token y se lee el siguiente (<b>${D.simbolos[p.pos]}</b>). Es el único movimiento que avanza la entrada.`;
 case 4:return "Se leyó $ y en la pila solo queda Z0: no hay nada pendiente. El programa <b>se acepta</b>.";}
}
function render(anim){
 const p=P[i];
 // tokens
 const T=$("tokens");T.innerHTML="";
 D.lexemas.forEach((l,k)=>{const s=document.createElement("span");s.className="tok"+(k<p.pos?" done":k===p.pos?" cur":"");s.textContent=l;T.appendChild(s)});
 // pila
 const S=$("stack");S.innerHTML="";
 const old=prevPila||[];
 const nuevos=anim&&p.regla===2?p.push:0; // los primeros 'push' simbolos son nuevos
 if(anim&&p.pop&&p.regla!==1&&p.regla!==2){const g=document.createElement("div");g.className="cell ghost "+clase(p.pop);g.textContent=p.pop;S.appendChild(g)}
 if(anim&&p.regla===2&&p.push===0){const g=document.createElement("div");g.className="cell ghost "+clase(p.pop);g.textContent=p.pop+" → ε";S.appendChild(g)}
 const nNuevos=anim?(p.regla===1?1:nuevos):0;
 p.pila.forEach((s,k)=>{const c=document.createElement("div");
  c.className="cell "+clase(s)+(k===0?" top":"")+(k<nNuevos?" push":"");c.textContent=s;S.appendChild(c)});
 prevPila=p.pila;
 $("estado").textContent=p.estado;
 const b=$("badge");b.textContent=NOMBRE_REGLA[p.regla];b.className="badge r"+p.regla;
 const d=$("delta");d.textContent=p.delta;d.className="delta r"+p.regla;
 $("expl").innerHTML=explica(p);
 $("cont").textContent=(i===0?"Inicio":"Movimiento "+(i-1))+" de "+(P.length-2);
 // historial
 const H=$("hist");H.innerHTML="<tr><th>#</th><th>Regla</th><th>Transición</th></tr>";
 for(let k=Math.max(0,i-60);k<=i;k++){const q=P[k];const tr=document.createElement("tr");
  tr.className="r"+q.regla+(k===i?" cur":"");tr.innerHTML=`<td>${k===0?"-":k-1}</td><td>${NOMBRE_REGLA[q.regla]}</td><td></td>`;
  tr.lastChild.textContent=q.delta;H.appendChild(tr)}
 $("hist").parentNode.scrollTop=1e6;
}
function sig(){if(i<P.length-1){i++;render(true);return true}parar();return false}
function ant(){if(i>0){i--;prevPila=null;render(false)}}
function parar(){if(timer){clearInterval(timer);timer=null}$("play").textContent="▶ Reproducir"}
function jugar(){if(timer){parar();return}
 if(i>=P.length-1){i=0;render(false)}
 $("play").textContent="⏸ Pausar";
 const ms=1700-$("vel").value*150;
 timer=setInterval(()=>{if(!sig())parar()},ms)}
$("play").onclick=jugar;$("next").onclick=()=>{parar();sig()};$("prev").onclick=()=>{parar();ant()};
$("reset").onclick=()=>{parar();i=0;prevPila=null;render(false)};
$("end").onclick=()=>{parar();i=P.length-1;prevPila=null;render(false)};
$("vel").oninput=()=>{if(timer){parar();jugar()}};
sel.onchange=cargar;
document.addEventListener("keydown",e=>{if(e.key==="ArrowRight"){parar();sig()}if(e.key==="ArrowLeft"){parar();ant()}if(e.key===" "){e.preventDefault();jugar()}});
cargar();
</script></body></html>
"""

if __name__ == "__main__":
    main()
