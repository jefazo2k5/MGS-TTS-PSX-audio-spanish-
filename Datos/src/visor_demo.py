"""Visor de las mezclas. Solo requiere la biblioteca estándar para generarlo.

generar(raiz, escenas) recibe recetas completas de uno o dos discos.
El HTML usa rutas relativas a la carpeta de salida y no realiza llamadas de red.
"""
from pathlib import Path
import base64
import hashlib
import json
import re


def _filas(detalle, hz):
    """Mantener la correspondencia registrada, incluidas las marcas sin pareja."""
    ingles = {p["n"]: p for p in detalle.get("palabras_en", ())}
    filas = []

    def marca(p, clave):
        v = p.get(clave + "_f")
        return None if v is None else round(1000 * v / hz)

    def estado(p):
        return ("p" if p.get("parcial") else "") + {
            "Baja confianza": "b", "Fuera del filtro": "f"
        }.get(p.get("estado"), "")

    def anotar(x, y):
        dif = x.get("desfase_ms")
        filas.append([
            x.get("texto", ""), marca(x, "inicio"), marca(x, "fin"),
            marca(x, "salida_inicio"), marca(x, "salida_fin"),
            y.get("texto", ""), marca(y, "inicio"), marca(y, "fin"),
            None if dif is None else round(dif, 1), estado(x), estado(y)
        ])

    for x in detalle.get("palabras_es", ()):
        anotar(x, ingles.pop(x.get("pareja"), {}))
    for y in ingles.values():
        anotar({}, y)
    filas.sort(key=lambda r: r[3] if r[3] is not None else r[6] or 0)
    return filas


def _compactar(e):
    disco, codigo = int(e["dvd"]), str(e["id"]).upper()
    if disco not in (1, 2) or not re.fullmatch(r"[0-9A-F]{6}", codigo):
        raise ValueError(f"Identificador de demo incorrecto: {disco}, {codigo!r}")
    hz = int(e.get("hz", 44100))
    bloques = []
    for b in e.get("bloques", ()):
        detalle = (b.get("receta") or {}).get("detalle") or {}
        aviso = b.get("aviso_sync") or ""
        motivo = b.get("motivo") or ""
        accion = b.get("accion", "GC")
        # Preferir el audio ya colocado al intervalo del rótulo.
        ini, fin = b.get("inicio_es"), b.get("fin_es")
        if ini is None or fin is None or fin <= ini or accion != "ES":
            ini, fin = b["inicio"], b["fin"]
        bloques.append(dict(
            l=str(b["de"]) if b["de"] == b["a"] else f'{b["de"]}–{b["a"]}',
            i=round(1000 * ini), f=round(1000 * fin),
            gc=b.get("texto") or "", es=b.get("es") or "", fuente=b.get("fuente") or "",
            accion=accion, aviso=aviso, motivo=motivo if accion != "ES" and motivo != aviso else "",
            metodo=b.get("metodo") or "", p=_filas(detalle, hz)
        ))
    return dict(dvd=disco, id=codigo, ruta=e['archivo'], tipo=e.get('etiqueta','Audio del DVD'), nota=e.get("nota") or "",
                dur=round(e["n"] * 1000 / hz), original=e.get("modo") == "original",
                motivo=(e.get("motivo") or "") if not bloques or e.get("modo") == "original" else "",
                b=bloques)


def generar(raiz, escenas):
    """Crear Escuchar.html a partir de una colección de diccionarios Receta.json."""
    destino = Path(raiz) / "Escuchar.html"
    datos = sorted(map(_compactar, escenas), key=lambda s: (s["dvd"], s["id"]))
    js = json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    js = js.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")
    firma = base64.b64encode(hashlib.sha256(_JS.encode()).digest()).decode()
    pagina = _HTML.replace("__FIRMA__", firma).replace("__JS__", _JS).replace("__DATOS__", js)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(pagina.encode("utf-8"))
    return destino


_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-__FIRMA__'; style-src 'unsafe-inline'; media-src 'self' file: blob:; base-uri 'none'; form-action 'none'">
<title>Revisión de diálogos · MGS</title>
<style>
:root{color-scheme:dark;--bg:#0e151b;--panel:#172129;--line:#35414a;--sub:#afbfcb;--ink:#f2f7f8;
--green:#72e6c6;--warn:#ffd18b;--red:#ffa89d;--mono:ui-monospace,Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,-apple-system,sans-serif}
header,main{max-width:1490px;margin:auto;padding:20px 3vw}
header,.row,.fit{display:flex;align-items:center;gap:10px}
header,.fit{justify-content:space-between}
header{flex-wrap:wrap;border-bottom:1px solid var(--line)}
.row{flex-wrap:wrap}
.logo{display:grid;place-items:center;width:44px;height:44px;border:1px solid #49867e;border-radius:12px;background:#1a3b39}
h1,h2,h3,p{margin:0;overflow-wrap:anywhere}
h1{font-size:clamp(18px,2.1vw,25px);letter-spacing:-.6px}
h2{font-size:21px;letter-spacing:-.4px}
h3{font-size:17px}
small,.small{font-size:13px;color:var(--sub)}
.eyebrow,.metric{font:600 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--green)}
.metric{color:var(--sub)}
.mono,time{font-family:var(--mono);font-variant-numeric:tabular-nums}
main{display:grid;grid-template-columns:clamp(285px,26vw,360px) minmax(0,1fr);align-items:start;gap:18px;padding-bottom:44px}
.box{border:1px solid var(--line);border-radius:15px;background:var(--panel);padding:18px;min-width:0}
.stack{display:grid;gap:14px;min-width:0}
aside{position:sticky;top:10px}
select,input,button{font:inherit;font-size:14px;border:1px solid #465762;color:var(--ink);background:#212e38;
min-width:0;min-height:37px;padding:8px 11px;border-radius:8px}
input,select{background:#101920}
select{max-width:100%}
button,select{cursor:pointer}
button:hover:enabled,select:hover{border-color:var(--green);background:#28413f}
button:disabled,input:disabled,select:disabled{opacity:.5;cursor:default}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible,[tabindex]:focus-visible{
outline:2px solid var(--green);outline-offset:3px}
button.primary{color:#102721;background:var(--green);font-weight:700;border-color:transparent}
button.primary:hover:enabled{background:#aaf3e3}
.full{width:100%}
.grow{flex:1}
#lista{max-height:calc(100vh - 388px);min-height:84px;overflow:auto;scrollbar-color:#556b73 transparent}
.corte{display:block;width:100%;text-align:left;background:transparent;border:0;border-bottom:1px solid var(--line);border-radius:0;
padding:12px 10px 12px 12px;box-shadow:inset 3px 0 transparent}
.corte[aria-current=true]{background:#183c3a;box-shadow:inset 3px 0 var(--green)}
.corte span.frase{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:5px;overflow-wrap:anywhere}
.corte time{font-size:12px;color:var(--sub)}
.tag{font-size:12px;font-weight:650;border-radius:5px;padding:3px 7px;color:var(--green);background:#173a36;display:inline-block}
.tag.warn,.notice{color:var(--warn);background:#3a3125}
.tag.missing{color:var(--red);background:#472e2c}
.tag.neutral{color:#c4d2dd;background:#2c3944}
.notice{padding:10px 13px;border-radius:8px;font-size:14px}
#origen{font-size:12px;max-width:390px;text-align:right}
#marco{min-width:0}
audio{display:block;width:100%;height:43px;accent-color:var(--green)}
#buscarTiempo{display:flex;gap:5px;align-items:center;flex-wrap:wrap}
#tiempo{width:110px;text-align:center;padding:8px;font:14px var(--mono)}
#reloj{font-size:14px;color:var(--green)}
#controles{justify-content:space-between}
summary{cursor:pointer}
.quiet{font-size:13px;line-height:1.55;color:var(--sub)}
.quote{display:grid;gap:6px;padding:4px 0}
#es{font-size:clamp(19px,1.9vw,25px);font-weight:550;line-height:1.32}
#gc{font-size:16px;color:#d7e3ed}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.rule{border-top:1px solid var(--line);padding-top:15px}
.table{overflow:auto;max-height:450px;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:left;padding:9px 10px;vertical-align:middle}
th{position:sticky;top:0;background:#243240;color:#cedbe4;z-index:1;font-size:12px;font-weight:600;white-space:nowrap}
tr+tr{border-top:1px solid #303d47}
td{font:13px var(--mono);white-space:nowrap}
td span{display:block;color:var(--sub);font-size:12px}
td.word{white-space:normal;overflow-wrap:anywhere;min-width:80px;font:600 14px system-ui,sans-serif}
td.word span{font-size:11px;font-weight:normal}
td button{font-weight:650;color:var(--green);text-align:left;overflow-wrap:anywhere;background:transparent;border:0;min-height:30px;padding:3px}
td.before{color:#cedce2}
td.after{color:var(--green)}
td.risk{color:var(--warn);font-weight:bold}
tr.playing{background:#224540}
tr.playing td:first-child{box-shadow:inset 3px 0 var(--green)}
[hidden]{display:none!important}
#nada{padding:24px}
@media(max-width:1120px){header,main{padding-left:16px;padding-right:16px}main{gap:12px}.box{padding:14px}.duo{grid-template-columns:1fr;gap:6px}}
@media(max-width:815px){main{grid-template-columns:minmax(0,1fr)}aside{position:static}#lista{max-height:180px}#origen{text-align:left}
.box{padding:13px}.stack{gap:11px}header{padding-top:14px;padding-bottom:14px}.fit{flex-wrap:wrap}#player{scroll-margin-top:12px}}
</style>
</head>
<body>
<header>
 <div class="row">
  <span class="logo" aria-hidden="true"><svg width="28" height="28" viewBox="0 0 28 28" fill="none" stroke="#72e6c6" stroke-width="2.4" stroke-linecap="round"><path d="M4 12v4M9 7v14M14 3v22M19 9v10M24 12v4"/></svg></span>
  <div><h1>Revisión de diálogos</h1><p id="total" class="small"></p></div>
 </div>
 <div class="row">
  <div id="origen" class="small" role="status">Audio local junto a Escuchar.html</div>
  <input type="file" id="archivos" webkitdirectory multiple accept=".ogg,.wav,audio/ogg,audio/wav" hidden>
  <button id="abrir">Elegir carpeta de audio</button><button id="volver" hidden>Restablecer</button>
 </div>
</header>
<noscript>Activa JavaScript para consultar las marcas y escuchar los archivos locales.</noscript>
<main>
 <aside class="box stack">
  <div class="fit"><h2>Explorar</h2><select id="dvd" aria-label="Filtrar por DVD"></select></div>
  <input class="full" type="search" id="buscar" placeholder="ID, escena, frase ES o palabra EN" aria-label="Buscar en todas las demos">
  <div class="fit">
   <select class="grow" id="filtro" aria-label="Filtrar bloques">
    <option value="todos">Todos los bloques</option>
    <option value="faltan">Pendientes de voz ES</option>
    <option value="avisos">Con aviso</option>
   </select>
   <button id="limpiar">Limpiar</button>
  </div>
  <div>
   <label class="small" id="conteo" for="escena"></label>
   <select class="full" id="escena" aria-label="Elegir demo"></select>
  </div>
  <div id="lista" aria-label="Bloques de la demo"></div>
  <p class="quiet">Pulsa un bloque para escucharlo. Los filtros y la búsqueda se aplican a todas las demos del disco seleccionado.</p>
 </aside>
 <section id="marco" class="stack">
  <div id="nada" class="box"><h2>Sin resultados</h2><p class="quiet">Prueba con otro texto o pulsa «Limpiar» para quitar los filtros.</p></div>
  <section id="player" class="box stack" hidden>
   <div class="fit"><div><p class="eyebrow" id="ident"></p><h2 id="titulo"></h2></div><span class="tag" id="tipo"></span></div>
   <p class="quiet" id="balance"></p>
   <p id="nota" class="notice" hidden></p>
   <audio id="audio" preload="metadata" controls aria-label="Audio de la demo"></audio>
   <p class="notice" id="error" role="alert" hidden></p>
   <div class="fit">
    <div id="reloj" class="mono"></div>
    <div id="buscarTiempo">
     <label class="small" for="tiempo">Ir al tiempo</label>
     <input id="tiempo" type="text" placeholder="01:23,500" aria-label="Tiempo en segundos o minutos y segundos">
     <button id="ir">Ir</button>
    </div>
   </div>
   <div class="row rule" id="controles">
    <div class="row"><button id="prev">‹ Anterior</button><button id="next">Siguiente ›</button></div>
    <div class="row">
     <label class="small" for="margen">Margen</label>
     <select id="margen"><option value="0">0 s</option><option value="250">0,25 s</option><option value="500" selected>0,5 s</option><option value="1000">1 s</option><option value="2000">2 s</option></select>
     <button class="primary" id="oir">▶ Escuchar bloque</button>
    </div>
   </div>
   <p id="modo" role="status" class="quiet"></p>
  </section>
  <article class="box stack" id="detalle" hidden>
   <div class="fit"><div><p class="eyebrow" id="bloque"></p><h3 id="rango" class="mono"></h3></div><div class="row" id="estado"></div></div>
   <div class="duo">
    <div class="quote"><p class="metric" id="leyenda">Guion PSX · ES</p><p id="es"></p></div>
    <div class="quote"><p class="metric">Subtítulo de GameCube</p><p id="gc"></p></div>
   </div>
   <p class="quiet" id="fuente"></p>
   <p class="notice" id="aviso" hidden></p>
   <div class="rule"><h3>Palabras y tiempos</h3><p class="quiet" id="info"></p></div>
   <div class="table" id="tabla" tabindex="0" role="region" aria-label="Comparación de palabras en español e inglés">
    <table><thead><tr>
     <th>Palabra ES</th><th>Antes · PSX</th><th>Después · DVD</th><th>Duración ES</th>
     <th>Palabra EN</th><th>Referencia · DVD</th><th>Desfase</th>
    </tr></thead><tbody id="filas"></tbody></table>
   </div>
   <p class="quiet" id="explica">Las parejas indican coincidencia temporal entre idiomas. Los tiempos se estiman a partir de la alineación del guion. El desfase compara los centros de las palabras. Un valor positivo indica que el español va más tarde. En ámbar se muestran diferencias mayores de 130 ms.</p>
  </article>
  <details class="box quiet">
   <summary>Ayuda de escucha</summary>
   <p>Abre este visor desde la carpeta de instalación. El reproductor utiliza los audios de DVD1 y DVD2. Si los has movido, elige la carpeta que los contiene. Si mezclas ambos discos, conserva las dos subcarpetas para distinguir los nombres repetidos. Los archivos se leen en tu equipo.</p>
   <p>El reproductor superior permite escuchar la pista completa. «Anterior» y «Siguiente» recorren los resultados, incluso entre demos. «Escuchar bloque» detiene el audio al final del margen indicado. El margen se aplica en ambos extremos y puede incluir parte de otra frase. «Ir» admite segundos o minutos y segundos.</p>
   <p>«Pendientes» reúne los bloques sin voz española insertada. «Con aviso» reúne los que requieren revisión de sincronía o de corte. En una mezcla, «Fondo» identifica un tramo sin locución añadida. En una pista original se mantiene el audio de GameCube.</p>
   <p>En la tabla se muestran los límites usados para cada palabra. «Parcial» indica que la marca se extiende fuera del corte. Los guiones indican datos sin pareja o sin medida. El inglés sirve de referencia de tiempo. Todos los botones de escucha reproducen el audio de la demo seleccionada.</p>
  </details>
 </section>
</main>
<script type="application/json" id="datos">__DATOS__</script>
<script>__JS__</script>
</body>
</html>
"""

_JS = r"""'use strict';
const $=id=>document.getElementById(id);
const audio=$('audio'), escenas=JSON.parse($('datos').textContent);
const lista=$('lista'), selector=$('escena'), filas=$('filas');
const txt=(id,valor)=>{$(id).textContent=valor};
function mostrar(id,valor){txt(id,valor);$(id).hidden=!valor}
function nodo(tag,valor,clase=''){
 const e=document.createElement(tag);e.className=clase;e.textContent=valor;return e
}
function texto(s){return String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}
function cuenta(n,uno,varios=uno+'s'){return n+' '+(n===1?uno:varios)}
function t(ms,dec=true){
 const n=Math.max(0,Math.round(ms));
 return String(Math.floor(n/60000)).padStart(2,'0')+':'+String(Math.floor(n/1000)%60).padStart(2,'0')+
        (dec?','+String(n%1000).padStart(3,'0'):'')
}
const nombre=s=>s.ruta;
const etiqueta=s=>'DVD '+s.dvd+' · '+s.id;
const pendientes=b=>b.accion!=='ES';
const discos=[...new Set(escenas.map(s=>s.dvd))];
if(discos.length>1)$('dvd').add(new Option('Ambos DVD',''));
discos.forEach(d=>$('dvd').add(new Option('DVD '+d,d)));
$('dvd').disabled=discos.length<2;
let total=0, faltan=0, avisos=0;
for(const s of escenas){
 s.clave=texto([etiqueta(s),s.nota,nombre(s)].join(' '));
 s.faltan=s.b.filter(pendientes).length;s.avisos=s.b.filter(b=>b.aviso).length;
 total+=s.b.length;faltan+=s.faltan;avisos+=s.avisos;
 s.b.forEach((b,k)=>{
  b.k=k;
  b.clave=texto([b.gc,b.es,b.fuente,b.aviso,b.motivo,...b.p.map(r=>r[5])].join(' '))
 })
}
txt('total',[cuenta(escenas.length,'demo'),cuenta(total,'bloque'),cuenta(faltan,'pendiente'),cuenta(avisos,'aviso')].join('  ·  '));
let grupos=[], pasos=[], grupo=null, actual=null, pista=null;
let url='', fuentes=new Map(), partida=0, detener=null, esperar=null, finAviso=0, raf=0;
let renglones=[], botones=new Map(), marcado=null;
const ms=()=>Math.round(audio.currentTime*1000);
function limpiarLimite(){
 detener=null;clearTimeout(finAviso);cancelAnimationFrame(raf);
}
function pausa(){
 partida++;audio.pause();esperar=null;limpiarLimite()
}
function preparar(s,forzar=false){
 if(!forzar&&s===pista)return;
 pausa();pista=s;mostrar('error','');
 audio.removeAttribute('src');
 if(url){URL.revokeObjectURL(url);url=''}
 if(s){
  const ruta=nombre(s), local=fuentes.get(ruta.toLowerCase());
  if(local)url=URL.createObjectURL(local);
  audio.src=url||ruta;
  txt('ident',etiqueta(s)+'  /  '+(local?'Carpeta elegida':'Audio de la instalación'));
 }
 audio.load()
}
function reloj(){
 if(!pista)return;
 txt('reloj',t(ms())+' / '+t(pista.dur))
}
function actualizar(){
 if(!pista||esperar!==null||audio.seeking)return;
 const ahora=ms();
 reloj();
 if(detener!==null&&!audio.paused&&ahora>=detener){
  const limite=detener;pausa();
  if(Math.abs(ahora-limite)>25)audio.currentTime=limite/1000;
  txt('modo','Fin del fragmento. Pulsa reproducir en el lector para continuar por la pista.');
  return
 }
 if(detener===null&&!audio.paused&&grupo){
  const b=grupo.b.find(x=>x.i<=ahora&&ahora<x.f);
  if(b&&actual!==b)bloque(b,true)
 }
 const activo=renglones.find(r=>r.i<=ahora&&ahora<r.f);
 if(activo!==marcado){
  if(marcado)marcado.tr.classList.remove('playing');
  if(activo)activo.tr.classList.add('playing');
  marcado=activo
 }
}
function vigilar(){
 cancelAnimationFrame(raf);actualizar();
 if(!audio.paused&&detener!==null)raf=requestAnimationFrame(vigilar)
}
function programarFin(){
 // El navegador puede suspender los fotogramas de una pestaña en segundo plano.
 clearTimeout(finAviso);
 if(detener===null||audio.paused||esperar!==null||audio.seeking)return;
 actualizar();
 if(detener!==null){
  const demora=(detener-ms())/(audio.playbackRate||1);
  finAviso=setTimeout(programarFin,Math.max(12,demora))
 }
}
function posicionar(){
 if(!pista||esperar===null||audio.readyState<1)return;
 const inicio=esperar;
 try{
  audio.currentTime=inicio/1000;
  esperar=null
 }catch(e){mostrar('error','No se puede acceder a ese punto del audio. Prueba a elegir la carpeta del disco.')}
}
function escuchar(inicio,fin=null){
 if(!pista)return;
 pausa();mostrar('error','');
 const token=partida;
 esperar=Math.min(pista.dur,Math.max(0,inicio));
 detener=fin===null?null:Math.min(pista.dur,fin);
 txt('modo',detener===null?'Reproducción continua.':'Fragmento de '+t(esperar)+' a '+t(detener)+'.');
 posicionar();
 const promesa=audio.play();
 if(promesa)promesa.catch(err=>{
  if(token===partida&&err.name!=='AbortError'){
   limpiarLimite();
   if(!audio.error)mostrar('error','No se pudo iniciar la reproducción. Comprueba el audio y pulsa reproducir en el lector.')
  }
 })
}
audio.addEventListener('loadedmetadata',()=>{posicionar();reloj()});
audio.addEventListener('timeupdate',actualizar);
audio.addEventListener('seeked',actualizar);
audio.addEventListener('seeked',programarFin);
audio.addEventListener('ratechange',programarFin);
audio.addEventListener('play',()=>{
 if(detener===null)txt('modo','Reproducción continua.');
 vigilar()
});
audio.addEventListener('playing',()=>{vigilar();programarFin()});
audio.addEventListener('pause',()=>{cancelAnimationFrame(raf);clearTimeout(finAviso)});
audio.addEventListener('ended',()=>{limpiarLimite();txt('modo','Fin de la pista.')});
audio.addEventListener('error',()=>{
 if(!pista||!audio.error)return;
 limpiarLimite();
 mostrar('error','No se pudo abrir '+nombre(pista)+'. Comprueba que el audio sigue en la carpeta de instalación. Usa un navegador compatible con WAV y Ogg Vorbis.')
});
function tags(b,destino){
 if(pendientes(b))destino.append(nodo('span',pista.original?'Original GC':b.accion==='Fondo'?'Fondo':'Pendiente','tag missing'));
 else destino.append(nodo('span','Voz ES','tag'));
 if(b.aviso)destino.append(nodo('span','Aviso','tag warn'))
}
function palabra(s,marca,a,z){
 const celda=nodo('td','','word');
 if(!s){celda.textContent='—';return celda}
 if(a!==null&&z!==null){
  const btn=nodo('button',s);
  btn.title='Escuchar la mezcla en '+t(a);
  btn.setAttribute('aria-label','Escuchar la mezcla en la marca de '+s);
  btn.onclick=()=>escuchar(a-180,z+180);
  celda.append(btn)
 }else celda.textContent=s;
 const estado=[];
 if(marca.includes('p'))estado.push('Parcial');
 if(marca.includes('b'))estado.push('Baja confianza');
 if(marca.includes('f'))estado.push('Fuera del filtro');
 if(estado.length)celda.append(nodo('span',estado.join(' · ')));
 return celda
}
function intervalo(a,z,clase=''){
 const td=nodo('td','—',clase);
 if(a!==null&&z!==null){td.textContent=t(a);td.append(nodo('span',t(z)))}
 return td
}
function diferencia(x){
 return (x>0?'+':'')+String(x).replace('.',',')+' ms'
}
function tabla(b){
 filas.replaceChildren();renglones=[];marcado=null;$('tabla').scrollTop=0;
 $('tabla').hidden=$('explica').hidden=!b.p.length;
 if(!b.p.length){
  txt('info',pendientes(b)?'No se insertó voz española en este bloque.':'Sin marcas de palabras para este bloque.');
  return
 }
 txt('info','Inicio y fin en min:seg,ms. Pulsa una palabra para escuchar ese punto de la mezcla.');
 for(const [es,a,z,i,f,en,j,k,d,ce,ci] of b.p){
  const tr=nodo('tr','');
  const dur=nodo('td','—');
  if(a!==null&&z!==null&&i!==null&&f!==null){
   dur.textContent=diferencia((f-i)-(z-a));
   dur.append(nodo('span',(z-a)+' → '+(f-i)+' ms'))
  }
  tr.append(palabra(es,ce,i,f),intervalo(a,z,'before'),intervalo(i,f,'after'),dur,
   palabra(en,ci,j,k),intervalo(j,k),nodo('td',d===null?'—':diferencia(d),Math.abs(d)>130?'risk':''));
  filas.append(tr);
  renglones.push({tr,i:i??j,f:f??k})
 }
}
function bloque(b,seguir=false){
 actual=b;
 $('detalle').hidden=!b;$('oir').disabled=$('margen').disabled=!b;
 if(!b){
  renglones=[];$('prev').disabled=$('next').disabled=true;return
 }
 const indice=grupo.inicio+grupo.b.indexOf(b);
 $('prev').disabled=indice<=0;$('next').disabled=indice+1>=pasos.length;
 for(const [bb,e] of botones)e.setAttribute('aria-current',String(bb===b));
 const el=botones.get(b);
 if(el){
  const a=el.getBoundingClientRect(),l=lista.getBoundingClientRect();
  if(a.top<l.top||a.bottom>l.bottom)lista.scrollTop+=a.top-l.top-(l.height-a.height)/2
 }
 txt('bloque','Bloque '+(b.k+1)+' de '+pista.b.length+' · '+(b.l.includes('–')?'Líneas ':'Línea ')+b.l);
 txt('rango',t(b.i)+' – '+t(b.f));
 $('estado').replaceChildren();tags(b,$('estado'));
 txt('leyenda',pendientes(b)?'Guion PSX · Sin insertar':'Guion PSX · ES');
 txt('es',b.es||'Sin texto de PSX disponible');txt('gc',b.gc||'—');
 mostrar('fuente',[b.fuente,b.metodo].filter(Boolean).join('  ·  '));
 mostrar('aviso',[b.motivo,b.aviso].filter(Boolean).join(' '));
 tabla(b);
 if(!seguir)txt('modo','Pulsa «Escuchar bloque» para oír el corte con margen o usa el reproductor para escuchar la demo completa.')
}
function aislado(){
 if(!actual)return;
 const margen=Number($('margen').value);
 escuchar(actual.i-margen,actual.f+margen)
}
function seleccionar(g,b=null,reproducir=false){
 pausa();grupo=g;lista.replaceChildren();botones.clear();
 $('nada').hidden=!!g;$('player').hidden=!g;
 if(!g){preparar(null);bloque(null);return}
 selector.value=String(grupos.indexOf(g));
 const s=g.s;
 preparar(s);
 txt('titulo',s.nota||'Demo '+s.id);txt('tipo',s.tipo);
 $('tipo').className=s.original?'tag neutral':'tag';
 txt('balance',[nombre(s),cuenta(s.b.length,'bloque'),cuenta(s.faltan,'pendiente'),cuenta(s.avisos,'aviso')].join('  ·  '));
 mostrar('nota',s.motivo);$('tiempo').value='';reloj();
 for(const x of g.b){
  const boton=nodo('button','','corte'),cab=nodo('span','','row');
  cab.append(nodo('time',t(x.i)+' · '+x.l,'grow'));tags(x,cab);
  boton.append(cab,nodo('span',x.es||x.gc||'Sin texto','frase'));
  boton.onclick=()=>{bloque(x);aislado()};
  lista.append(boton);botones.set(x,boton)
 }
 if(!g.b.length){
  lista.append(nodo('p','Sin bloques de diálogo. Puedes escuchar la pista completa.','quiet'));
  txt('modo','Utiliza el reproductor para escuchar la pista completa.')
 }
 bloque(b||g.b[0]||null);
 if(reproducir)aislado()
}
function mover(delta){
 if(!actual)return;
 const paso=pasos[grupo.inicio+grupo.b.indexOf(actual)+delta];
 if(!paso)return;
 if(grupo===paso.g){bloque(paso.b);aislado()}else seleccionar(paso.g,paso.b,true)
}
function filtrar(){
 const clave=texto($('buscar').value).trim().split(/\s+/).filter(Boolean);
 const f=$('filtro').value,d=$('dvd').value;
 grupos=[];pasos=[];selector.replaceChildren();
 for(const s of escenas){
  if(d&&s.dvd!==Number(d))continue;
  const buscar=clave.filter(v=>!s.clave.includes(v));
  const bs=s.b.filter(b=>(f==='todos'||(f==='faltan'?pendientes(b):b.aviso))&&buscar.every(q=>b.clave.includes(q)));
  if(!bs.length&&(f!=='todos'||s.b.length||buscar.length))continue;
  const g={s,b:bs,inicio:pasos.length};
  selector.add(new Option(etiqueta(s)+' · '+(s.nota||'Sin título')+' ('+bs.length+')',grupos.length));
  grupos.push(g);
  for(const b of bs)pasos.push({g,b})
 }
 selector.disabled=!grupos.length;
 txt('conteo',cuenta(grupos.length,'demo')+' · '+cuenta(pasos.length,'bloque'));
 const g=grupos.find(g=>g.s===pista)||grupos[0];
 seleccionar(g,g&&g.b.includes(actual)?actual:null)
}
function ir(){
 if(!pista)return;
 const valor=$('tiempo').value.trim().replace(',','.');
 const valida=/^(?:\d+:[0-5]?\d|\d+)(?:\.\d{1,3})?$/.test(valor);
 const partes=valor.split(':');
 const pos=Math.round((partes.length===2?Number(partes[0])*60+Number(partes[1]):Number(valor))*1000);
 if(!valida||pos>=pista.dur){
  txt('modo','Introduce un tiempo entre 0 y '+t(pista.dur)+' en segundos o en min:seg,ms.');return
 }
 const b=grupo.b.find(x=>x.i<=pos&&pos<x.f);
 if(b)bloque(b);
 escuchar(pos)
}
$('tiempo').onkeydown=ev=>{if(ev.key==='Enter')ir()};
$('ir').onclick=ir;$('prev').onclick=()=>mover(-1);$('next').onclick=()=>mover(1);$('oir').onclick=aislado;
$('buscar').oninput=filtrar;$('dvd').onchange=filtrar;$('filtro').onchange=filtrar;
selector.onchange=()=>seleccionar(grupos[Number(selector.value)]);
$('limpiar').onclick=()=>{
 $('buscar').value='';$('filtro').value='todos';$('dvd').selectedIndex=0;filtrar()
};
const entrada=$('archivos');
if(!('webkitdirectory' in entrada))txt('abrir','Elegir archivos de audio');
$('abrir').onclick=()=>entrada.click();
entrada.onchange=()=>{
 const ficheros=[...entrada.files];entrada.value='';
 if(!ficheros.length)return;
 const archivos=new Map(),duplicados=new Set();
 const conocidos=new Map(escenas.map(s=>[nombre(s).toLowerCase().split('/').slice(-2).join('/'),nombre(s).toLowerCase()]));
 const predeterminado=Number($('dvd').value)||pista?.dvd||discos[0];
 for(const file of ficheros){
  const ruta=(file.webkitRelativePath||file.name).toLowerCase().split('/');
  const base=ruta.pop();
  if(!/^demo_[0-9a-f]{6}\.(ogg|wav)$/.test(base))continue;
  const carpeta=ruta.reverse().find(n=>/^dvd[12]$/.test(n));
  const clave=(carpeta||'dvd'+predeterminado)+'/'+base;
  if(!conocidos.has(clave))continue;
  if(archivos.has(conocidos.get(clave)))duplicados.add(conocidos.get(clave));
  archivos.set(conocidos.get(clave),file)
 }
 for(const clave of duplicados)archivos.delete(clave);
 if(!archivos.size){
  txt('origen','Sin audios compatibles o nombres repetidos. Elige la carpeta de un DVD.');return
 }
 for(const [k,v] of archivos)fuentes.set(k,v);
 txt('origen',cuenta(fuentes.size,'audio elegido','audios elegidos')+' · Sin subcarpeta se usa DVD '+predeterminado+'.');
 $('volver').hidden=false;preparar(pista,true);reloj();
 if(pista)txt('modo','Carpeta actualizada. Las demos sin archivo elegido se leen desde el paquete.')
};
$('volver').onclick=()=>{
 fuentes.clear();preparar(pista,true);reloj();
 txt('origen','Audio local junto a Escuchar.html');$('volver').hidden=true
};
filtrar();
"""
