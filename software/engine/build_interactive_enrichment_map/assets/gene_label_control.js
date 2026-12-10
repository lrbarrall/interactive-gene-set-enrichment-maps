/* MIT: prominent, keyboard-accessible control for the existing gene labels. */
(() => {
  'use strict';
  const input=document.getElementById('show-edge-genes');
  const bar=document.getElementById('gene-label-bar');
  const viewport=document.getElementById('network-viewport');
  const svg=document.getElementById('network');
  if(!input||!bar||!viewport||!svg)return;
  // Put the control beside the graphic, after the optional analyses and exports.
  viewport.before(bar);
  const style=document.createElement('style');
  style.textContent=`
    .figure-shell{overflow:clip}
    .gene-label-bar{position:sticky;top:0;z-index:12;display:flex;align-items:center;gap:10px 18px;flex-wrap:wrap;padding:10px 18px;background:#f0f9fa;border-top:1px solid #b6d9df;border-bottom:2px solid #0e7490;color:#17394a;font:13px/1.4 Arial,sans-serif}
    .gene-label-toggle{display:inline-flex;align-items:center;gap:14px;min-height:50px;box-sizing:border-box;padding:9px 14px;border:2px solid #0e7490;border-radius:7px;background:white;color:#12485b;cursor:pointer;user-select:none;flex-shrink:0}
    .gene-label-title{font-size:16px;font-weight:700}.gene-label-state{min-width:30px;font-size:13px;font-weight:700;letter-spacing:.04em}
    .gene-label-toggle input[type=checkbox]{appearance:none;-webkit-appearance:none;position:relative;display:block;box-sizing:border-box;width:46px;height:26px;margin:0;border:2px solid #64748b;border-radius:15px;background:#cbd5e1;cursor:pointer;flex-shrink:0}
    .gene-label-toggle input[type=checkbox]::before{content:'';position:absolute;width:16px;height:16px;left:3px;top:3px;border-radius:50%;background:white;box-shadow:0 1px 3px #33415555;transition:transform .12s}
    .gene-label-toggle input[type=checkbox]:checked{background:#0e7490;border-color:#0e7490}
    .gene-label-toggle input[type=checkbox]:checked::before{transform:translateX(20px)}
    .gene-label-toggle.is-on{background:#0e7490;color:white}.gene-label-toggle.is-on input[type=checkbox]:checked{border-color:#e0f2fe;background:#07566c}
    .gene-label-toggle:focus-within{outline:3px solid #f59e0b;outline-offset:3px}.gene-label-toggle input:focus-visible{outline:none}
    @media(max-width:700px){.gene-label-bar{padding:9px 10px;gap:9px 12px}.gene-label-toggle{min-height:52px;padding:10px 13px}}
    @media(prefers-reduced-motion:reduce){.gene-label-toggle input[type=checkbox]::before{transition:none}}
  `;
  document.head.append(style);
  function sync(){
    const on=input.checked;
    svg.classList.toggle('show-edge-genes',on);
    document.getElementById('gene-label-toggle').classList.toggle('is-on',on);
    document.getElementById('gene-label-state').textContent=on?'ON':'OFF';
  }
  function toggle(){input.checked=!input.checked;input.dispatchEvent(new Event('change',{bubbles:true}));}
  input.addEventListener('change',sync);
  document.addEventListener('keydown',event=>{
    if(event.key.toLowerCase()!=='g'||event.repeat||event.altKey||event.ctrlKey||event.metaKey||event.shiftKey)return;
    if(event.target!==input&&event.target.closest?.('input,textarea,select,button,[contenteditable=true]'))return;
    event.preventDefault();toggle();
  });
  window.__geneLabelControl={toggle,sync};sync();
})();
