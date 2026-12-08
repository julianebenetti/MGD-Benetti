// Roda dentro da página da Shopee. NÃO faz nenhum pedido: só observa as respostas que a própria página já
// recebe e repassa: (1) as avaliações do produto; (2) os produtos de QUALQUER página de lista que você abrir
// (Oferta Relâmpago, Ofertas Exclusivas, busca, categoria, loja, página inicial, portal de afiliados...), com o
// nome da página/aba de onde vieram, para o robô separar no Telegram.
(() => {
  const RE = /rating|review/i;
  const API = /\/api\/|graphql|\/backend\//i;   // respostas de dados (JSON) da própria página

  function scan(obj, out, depth) {
    if (!obj || typeof obj !== 'object' || depth > 6) return;
    if (Array.isArray(obj)) {
      for (const o of obj) {
        if (o && typeof o === 'object' && typeof o.comment === 'string' && ('rating_star' in o || 'rating' in o)) out.push(o);
        else scan(o, out, depth + 1);
      }
    } else {
      for (const k in obj) scan(obj[k], out, depth + 1);
    }
  }

  // Produtos de uma lista: qualquer objeto com id do produto, id da loja e nome (formatos do site e do portal)
  function scanItems(obj, out, depth) {
    if (!obj || typeof obj !== 'object' || depth > 9) return;
    if (Array.isArray(obj)) { for (const o of obj) scanItems(o, out, depth + 1); return; }
    const item = obj.itemid ?? obj.item_id ?? obj.itemId;
    const shop = obj.shopid ?? obj.shop_id ?? obj.shopId;
    const name = obj.name || obj.item_name || obj.productName || obj.product_name || obj.title;
    if (item && shop && typeof name === 'string' && name.length > 3) {
      out.push({itemid: item, shopid: shop, nome: name.slice(0, 200),
                fim: obj.end_time || obj.flash_sale_end_time || 0});
      return;
    }
    for (const k in obj) scanItems(obj[k], out, depth + 1);
  }

  function clean(t) { return (t || '').replace(/\s+/g, ' ').trim(); }

  // A aba escolhida na tela (ex.: "Ofertas Exclusivas"), se houver
  function activeTab() {
    const sel = '[aria-selected="true"], [role="tab"][class*="active"], [class*="tab"][class*="active"], ' +
                '[class*="tab"][class*="selected"], [class*="Tab"][class*="active"], [class*="Tab"][class*="selected"]';
    for (const el of document.querySelectorAll(sel)) {
      const t = clean(el.innerText);
      if (t.length >= 3 && t.length <= 40 && !/\n/.test(el.innerText.trim())) return t;
    }
    return '';
  }

  function heading() {
    const h = document.querySelector('h1');
    const t = clean(h && h.innerText);
    return t && t.length <= 60 ? t : clean(document.title.replace(/\|.*$/, '').replace(/- ?Shopee.*$/i, ''));
  }

  // Nome da página de onde os produtos vieram (vira o título da lista no Telegram). null = não copia (página de produto)
  function pageName() {
    const path = location.pathname, params = new URLSearchParams(location.search);
    if (/-i\.\d+\.\d+/.test(path) || /^\/product\//.test(path)) return null;   // página de um produto: só avaliações
    if (/flash_sale|flashsale/i.test(path)) return 'Oferta Relâmpago';
    const tab = activeTab();
    if (/affiliate\./.test(location.hostname)) return 'Portal de afiliados: ' + (tab || heading() || 'ofertas');
    if (/^\/search/.test(path)) return 'Busca: ' + (params.get('keyword') || '').slice(0, 40);
    if (/-cat\.\d+|\/cat\./.test(path)) return 'Categoria: ' + (heading() || path.split('/').pop()).slice(0, 40);
    if (path === '/' || path === '') return 'Página inicial' + (tab ? ': ' + tab : '');
    return (tab || heading() || path.replace(/^\//, '') || 'Shopee').slice(0, 60);
  }

  function handleItems(url, text) {
    let data;
    try { data = JSON.parse(text); } catch (e) { return; }
    const found = [];
    scanItems(data, found, 0);
    if (!found.length) return;
    // espera a tela trocar a aba/título (o clique na aba dispara o pedido antes de a tela mudar)
    setTimeout(() => {
      const page = pageName();
      if (page) window.postMessage({__afilidash: 'produtos', page: location.href, pagina: page, items: found},
                                   location.origin);
    }, 400);
  }

  function route(url, text) {
    if (!text || text.length > 8000000) return;
    if (RE.test(url)) handle(url, text);
    else if (API.test(url)) handleItems(url, text);
  }

  function handle(url, text) {
    let data;
    try { data = JSON.parse(text); } catch (e) { return; }
    const found = [];
    scan(data, found, 0);
    if (!found.length) return;
    window.postMessage({
      __afilidash: 'avaliacoes',
      page: location.href,
      ratings: found.map(r => ({
        itemid: r.itemid, shopid: r.shopid, cmtid: r.cmtid,
        estrelas: r.rating_star ?? r.rating,
        comentario: r.comment,
        variacao: (r.product_items && r.product_items[0] && r.product_items[0].model_name) || ''
      }))
    }, location.origin);
  }

  const origFetch = window.fetch;
  window.fetch = async function (...args) {
    const resp = await origFetch.apply(this, args);
    try {
      const url = typeof args[0] === 'string' ? args[0] : (args[0] && args[0].url) || '';
      if (RE.test(url) || API.test(url)) resp.clone().text().then(t => route(url, t)).catch(() => {});
    } catch (e) { /* nunca atrapalha a página */ }
    return resp;
  };

  const origOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (method, url, ...rest) {
    this.__afilidashUrl = String(url);
    return origOpen.call(this, method, url, ...rest);
  };
  const origSend = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (...args) {
    this.addEventListener('load', () => {
      try {
        const url = this.__afilidashUrl || '';
        if (!RE.test(url) && !API.test(url)) return;
        if (this.responseType === '' || this.responseType === 'text') route(url, this.responseText);
        else if (this.responseType === 'json') route(url, JSON.stringify(this.response));
      } catch (e) { /* nunca atrapalha a página */ }
    });
    return origSend.apply(this, args);
  };
})();
