// Ponte entre a página (inject.js) e a extensão (background.js).
window.addEventListener('message', e => {
  if (e.source === window && e.data && ['avaliacoes', 'relampago', 'produtos'].includes(e.data.__afilidash)) {
    chrome.runtime.sendMessage(e.data).catch(() => {});
  }
});
