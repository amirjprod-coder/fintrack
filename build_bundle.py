#!/usr/bin/env python3
"""Bundle index.html + icons + manifest into a single self-contained FinTrack.html
for AirDropping to a phone. Icons are embedded as data: URIs (read straight from
disk, so no transcription errors). The service worker is dropped (it can't run from
a file:// URL); the web manifest is injected at runtime via a Blob URL so the file
still installs nicely if it's ever served over http/https."""
import base64, re, sys

def data_uri(path):
    with open(path, 'rb') as f:
        return 'data:image/png;base64,' + base64.b64encode(f.read()).decode('ascii')

ICON180 = data_uri('icon-180.png')
ICON192 = data_uri('icon-192.png')
ICON512 = data_uri('icon-512.png')

with open('index.html', encoding='utf-8') as f:
    html = f.read()

# 1) inline the icon links as data URIs
html = html.replace('href="icon-180.png"', 'href="%s"' % ICON180)
html = html.replace('href="icon-192.png"', 'href="%s"' % ICON192)

# 2) give the manifest <link> an id and no external href (injected at runtime below)
html = html.replace('<link rel="manifest" href="manifest.webmanifest" />',
                    '<link rel="manifest" id="mfst" />')

# 3) replace the service-worker registration block with a runtime manifest builder
sw_block = """/* ---------- PWA: register service worker + auto-reload on new version ---------- */
if('serviceWorker' in navigator){
  window.addEventListener('load',()=>{
    navigator.serviceWorker.register('sw.js').then(reg=>{ reg.update(); }).catch(()=>{/* ignore on insecure origins */});
  });
  // When a new service worker takes control, reload once so the latest code shows.
  let _reloaded=false;
  navigator.serviceWorker.addEventListener('controllerchange',()=>{
    if(_reloaded)return;_reloaded=true;location.reload();
  });
}"""

bundle_block = """/* ---------- PWA: inline manifest (single-file build, no external assets) ---------- */
(function(){
  var ICON192=%r, ICON512=%r;
  var mf={
    name:'FinTrack \\u2014 Budget & Expenses', short_name:'FinTrack',
    description:'Personal budget, expense, receipt and debt-paydown tracker. Data stays on this device.',
    display:'standalone', orientation:'portrait',
    background_color:'#0b1120', theme_color:'#0f172a',
    icons:[
      {src:ICON192, sizes:'192x192', type:'image/png', purpose:'any'},
      {src:ICON512, sizes:'512x512', type:'image/png', purpose:'any'},
      {src:ICON512, sizes:'512x512', type:'image/png', purpose:'maskable'}
    ]
  };
  try{
    var blob=new Blob([JSON.stringify(mf)],{type:'application/manifest+json'});
    var link=document.getElementById('mfst');
    if(link) link.href=URL.createObjectURL(blob);
  }catch(e){}
  // Service workers can't run from a file:// URL; only register when served over http(s).
  if(location.protocol!=='file:' && 'serviceWorker' in navigator){
    window.addEventListener('load',function(){
      var swCode=\"const C='fintrack-v1';self.addEventListener('fetch',function(){});\";
      // (offline cache is provided by the hosted version; the single file is already self-contained)
    });
  }
})();""" % (ICON192, ICON512)

if sw_block not in html:
    print('ERROR: could not find service-worker block to replace', file=sys.stderr)
    sys.exit(1)
html = html.replace(sw_block, bundle_block)

# sanity: no external app asset references should remain
leftovers = re.findall(r'(icon-\d+\.png|manifest\.webmanifest|sw\.js)', html)
if leftovers:
    print('WARNING: leftover external refs:', set(leftovers), file=sys.stderr)

with open('FinTrack.html', 'w', encoding='utf-8') as f:
    f.write(html)
print('wrote FinTrack.html (%d KB)' % (len(html.encode('utf-8')) // 1024))
