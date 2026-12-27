'use strict';
let installPrompt=null;
const installButton=document.querySelector('#installapp');
const help=document.querySelector('#installhelp');
const connected=!!document.querySelector('meta[name="commonroom-server"]');
window.addEventListener('beforeinstallprompt',event=>{event.preventDefault();installPrompt=event;});
installButton.addEventListener('click',async()=>{
 if(installPrompt){await installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;return;}
 document.querySelector('#installkind').textContent=connected?
  'This installs a shortcut to this connected room. The server must remain reachable; your token is entered again after relaunch. No room records or tokens are stored offline.':
  'This installs the example, not a hosted AI team. For real work, install your own HTTPS room address or download the desktop server.';
 help.showModal();
});
// Do not install a service worker on live rooms: avoid caching their responses or owner cookie page.
if('serviceWorker' in navigator&&!connected)navigator.serviceWorker.register('./sw.js').catch(()=>{});
