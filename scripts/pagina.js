// Tema, idioma, dica e canvas: o que todas as páginas dos projetos compartilham.
const raiz = document.documentElement, $ = s => document.querySelector(s);
let idioma = new URLSearchParams(location.search).get('lang') || (navigator.language || 'pt').slice(0, 2);
idioma = idioma === 'pt' ? 'pt' : 'en';
const T = (pt, en) => idioma === 'pt' ? pt : en;
const num = (v, casas = 0) => v.toLocaleString(idioma === 'pt' ? 'pt-BR' : 'en-US', {minimumFractionDigits: casas, maximumFractionDigits: casas});
const cor = nome => getComputedStyle(raiz).getPropertyValue('--' + nome).trim();
const aoMudar = [];
const redesenhar = () => aoMudar.forEach(f => f());
function aplicarIdioma() {
  raiz.lang = T('pt-BR', 'en');
  document.querySelectorAll('[data-en]').forEach(e => { e.dataset.pt ??= e.innerHTML; e.innerHTML = e.dataset[idioma]; });
  document.querySelectorAll('[data-idioma]').forEach(b => b.setAttribute('aria-pressed', b.dataset.idioma === idioma));
}
function aplicarTema(t) {
  raiz.dataset.theme = t;
  $('#tema').textContent = t === 'dark' ? T('Claro', 'Light') : T('Escuro', 'Dark');
}
let guardado = null;
try { guardado = localStorage.getItem('tema'); } catch {}
const tema = () => raiz.dataset.theme;
aplicarIdioma();
aplicarTema(guardado || (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'));
$('#tema').onclick = () => { aplicarTema(tema() === 'dark' ? 'light' : 'dark'); try { localStorage.setItem('tema', tema()); } catch {} redesenhar(); };
document.querySelectorAll('[data-idioma]').forEach(b => b.onclick = () => { idioma = b.dataset.idioma; aplicarIdioma(); aplicarTema(tema()); redesenhar(); });
function preparar(canvas, altura) {
  const largura = canvas.clientWidth, d = Math.min(devicePixelRatio || 1, 2);
  canvas.style.height = altura + 'px';
  if (canvas.width !== Math.round(largura * d) || canvas.height !== Math.round(altura * d)) { canvas.width = largura * d; canvas.height = altura * d; }
  const c = canvas.getContext('2d');
  c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, largura, altura);
  return [c, largura];
}
function dica(quadro, x, y, html) {
  const e = quadro.querySelector('.dica');
  if (!html) return e.classList.remove('on');
  e.innerHTML = html; e.classList.add('on');
  const w = e.offsetWidth, h = e.offsetHeight;
  e.style.transform = `translate(${Math.max(0, Math.min(quadro.clientWidth - w, x - w / 2))}px,${y - h - 14 < -40 ? y + 20 : y - h - 14}px)`;
}
new ResizeObserver(redesenhar).observe(document.body);
document.fonts?.ready.then(redesenhar);
