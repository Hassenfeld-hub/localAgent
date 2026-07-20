"""桌面客户端主题:颜色令牌 + 从设计稿复制的 CSS。"""

THEME: dict[str, str] = {
    "bg": "#151A17",
    "panel": "#1B221D",
    "panel_2": "#233028",
    "paper": "#ECE6D6",
    "paper_2": "#F4EFE2",
    "ink": "#2A2620",
    "ink_soft": "#6A6152",
    "rule": "#324038",
    "amber": "#E0A458",
    "amber_deep": "#B9802F",
    "sage": "#7FA67A",
    "sage_deep": "#5C7A57",
    "rust": "#B5573A",
}

# 字体引入 + 全局样式。类名沿用 design/ui-mockup.html 的设计稿,确保 1:1 还原。
THEME_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#151A17; --panel:#1B221D; --panel-2:#233028;
  --paper:#ECE6D6; --paper-2:#F4EFE2;
  --ink:#2A2620; --ink-soft:#6A6152; --rule:#324038;
  --amber:#E0A458; --amber-deep:#B9802F;
  --sage:#7FA67A; --sage-deep:#5C7A57; --rust:#B5573A;
}
.nicegui-content, .nps-content{background:var(--bg)!important;color:var(--paper)!important;font-family:"IBM Plex Sans",system-ui,sans-serif;padding:0!important;align-items:stretch!important;}
.win{display:grid;grid-template-rows:auto 1fr;width:100%;height:100vh;}

/* header — brand rule + live status */
.head{display:flex;align-items:center;gap:10px;padding:10px 16px;background:#0E1310;border-bottom:1px solid #000;position:relative;}
.head::after{content:"";position:absolute;left:0;right:auto;bottom:-1px;width:140px;height:2px;background:linear-gradient(90deg,var(--amber),transparent);}
.head .brand{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--amber);font-weight:500;}
.head .meta{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#7d8a82;margin-left:auto;}
.head .status{display:inline-flex;align-items:center;gap:6px;font-family:"IBM Plex Mono",monospace;font-size:10px;letter-spacing:.08em;color:var(--sage);}
.head .status .pip{width:7px;height:7px;border-radius:50%;background:var(--sage);box-shadow:0 0 6px var(--sage);}
.head .status.bad{color:var(--rust);}
.head .status.bad .pip{background:var(--rust);box-shadow:0 0 6px var(--rust);}

.body{display:grid;grid-template-columns:208px 1fr 248px;min-height:0;min-width:0;}
.rail{background:var(--panel);border-right:1px solid #0C100D;padding:18px 14px;display:flex;flex-direction:column;gap:18px;overflow:auto;}
.rail-label{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:#6f7d74;}
.rail-val{font-size:12.5px;color:#cdd3cb;}
.rail-val .k{color:#8a948b;font-family:"IBM Plex Mono",monospace;font-size:11px;}
.toggle{display:flex;align-items:center;justify-content:space-between;font-size:12px;color:#cdd3cb;cursor:pointer;}
.switch{width:30px;height:16px;border-radius:9px;background:#2a342d;position:relative;border:1px solid #0C100D;}
.switch.on{background:var(--sage-deep);}
.switch::after{content:"";position:absolute;top:1px;left:1px;width:12px;height:12px;border-radius:50%;background:var(--paper-2);transition:.2s;}
.switch.on::after{left:15px;}
.rail-btn{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#cdbfa6;background:transparent;border:1px solid var(--rule);padding:8px 10px;border-radius:6px;cursor:pointer;text-align:left;margin-top:auto;}
.rail-btn:hover{border-color:var(--amber-deep);}

/* center chat */
.chat{display:flex;flex-direction:column;min-height:0;background:var(--bg);}
.chat-head{padding:12px 20px;border-bottom:1px solid #0C100D;display:flex;align-items:baseline;gap:10px;}
.chat-head h1{margin:0;font-size:15px;font-weight:600;}
.chat-head .meta{font-family:"IBM Plex Mono",monospace;font-size:10.5px;color:#6f7d74;}
.scroll{flex:1;overflow:auto;padding:18px 20px 8px;display:flex;flex-direction:column;gap:14px;}
.scroll::-webkit-scrollbar{width:8px;}
.scroll::-webkit-scrollbar-thumb{background:#2a342d;border-radius:4px;}
.scroll::-webkit-scrollbar-thumb:hover{background:#3a4a40;}

/* empty state — invitation to act */
.empty{margin:auto;display:flex;flex-direction:column;gap:12px;align-items:flex-start;padding:24px 4px;max-width:460px;}
.empty .eyebrow{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--sage);display:inline-flex;align-items:center;gap:7px;}
.empty .eyebrow .pip{width:6px;height:6px;border-radius:50%;background:var(--sage);box-shadow:0 0 6px var(--sage);}
.empty .lead{font-size:15px;color:#dde3db;font-weight:500;}
.empty .sub{font-family:"IBM Plex Mono",monospace;font-size:10.5px;color:#5f6d64;line-height:1.7;}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px;}
.chip{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#cdbfa6;background:var(--panel-2);border:1px solid var(--rule);padding:7px 11px;border-radius:6px;cursor:pointer;transition:border-color .15s,color .15s;line-height:1.2;}
.chip:hover{border-color:var(--amber-deep);color:var(--amber);}
.chip .pre{color:var(--amber-deep);margin-right:7px;font-weight:600;}

.msg{display:flex;flex-direction:column;max-width:78%;}
.msg.user{align-self:flex-end;align-items:flex-end;}
.msg.agent{align-self:flex-start;}
.bubble{padding:11px 14px;border-radius:10px;font-size:13.5px;line-height:1.6;white-space:normal;word-break:break-word;}
.msg.user .bubble{background:#241C12;color:#F0E3CC;border:1px solid var(--amber-deep);border-bottom-right-radius:3px;white-space:pre-wrap;}
.msg.agent .bubble{background:var(--paper);color:var(--ink);border-bottom-left-radius:3px;box-shadow:0 1px 0 rgba(0,0,0,.25),0 14px 30px -22px rgba(0,0,0,.7);}
.msg.agent .bubble .hl{background:rgba(224,164,88,.32);padding:0 2px;border-radius:2px;}
.msg.agent .bubble .cur{color:var(--amber);}
/* markdown rendered inside agent bubble */
.msg.agent .bubble p{margin:0 0 .5em;}
.msg.agent .bubble p:last-child{margin-bottom:0;}
.msg.agent .bubble h1,.msg.agent .bubble h2,.msg.agent .bubble h3,.msg.agent .bubble h4,.msg.agent .bubble h5,.msg.agent .bubble h6{margin:.6em 0 .35em;line-height:1.3;font-weight:600;}
.msg.agent .bubble h1{font-size:1.25em;}
.msg.agent .bubble h2{font-size:1.15em;}
.msg.agent .bubble h3{font-size:1.05em;}
.msg.agent .bubble ul,.msg.agent .bubble ol{margin:0 0 .5em;padding-left:1.4em;}
.msg.agent .bubble li{margin:.15em 0;}
.msg.agent .bubble li>ul,.msg.agent .bubble li>ol{margin:.15em 0;}
.msg.agent .bubble code{font-family:"IBM Plex Mono",monospace;font-size:.88em;background:rgba(42,38,32,.10);padding:1px 5px;border-radius:4px;}
.msg.agent .bubble pre{margin:0 0 .5em;background:#1c1714;border:1px solid #3a3228;border-radius:7px;padding:10px 12px;overflow:auto;}
.msg.agent .bubble pre code{background:transparent;color:#e7dfcf;font-size:.85em;padding:0;}
.msg.agent .bubble a{color:var(--amber-deep);text-decoration:underline;text-underline-offset:2px;}
.msg.agent .bubble blockquote{margin:0 0 .5em;padding:.1em 0 .1em .9em;border-left:3px solid var(--amber);color:var(--ink-soft);}
.msg.agent .bubble blockquote p{margin:0;}
.msg.agent .bubble table{border-collapse:collapse;margin:0 0 .5em;font-size:.92em;}
.msg.agent .bubble th,.msg.agent .bubble td{border:1px solid #cabf9f;padding:4px 8px;}
.msg.agent .bubble th{background:rgba(42,38,32,.06);}
.msg.agent .bubble hr{border:0;border-top:1px solid #cdbfa6;margin:.6em 0;}
.msg.agent .bubble strong{font-weight:600;}
.msg.agent .bubble img{max-width:100%;}
.who{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.1em;text-transform:uppercase;color:#6f7d74;margin-bottom:5px;padding:0 2px;}
.msg.user .who{color:var(--amber-deep);}

/* tool steps — punched stamps */
.steps{display:flex;flex-direction:column;gap:8px;margin:2px 0 2px 14px;position:relative;padding-left:14px;}
.steps::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--rule);}
.step{position:relative;display:flex;flex-direction:column;gap:6px;background:var(--panel);border:1px solid #2a342d;border-radius:7px;padding:9px 11px 9px 30px;box-shadow:0 1px 0 rgba(0,0,0,.18);}
.step .n{position:absolute;left:-7px;top:9px;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;background:var(--bg);color:var(--amber);border:1px solid var(--amber-deep);border-radius:9px;padding:1px 5px;}
.step .tname{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--sage);}
.step .tname.err{color:var(--rust);}
.step .io{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;font-family:"IBM Plex Mono",monospace;font-size:10.5px;}
.step .io .k{color:#6f7d74;}
.step .io .v{color:#cdd3cb;white-space:pre-wrap;word-break:break-all;}

/* composer — restored */
.composer{border-top:1px solid #0C100D;padding:12px 20px 14px;display:flex;gap:10px;align-items:flex-end;background:var(--bg);}
.composer .q-field{flex:1;}
.composer .q-field__control{background:var(--panel)!important;border:1px solid var(--rule)!important;border-radius:9px!important;min-height:44px;box-shadow:none!important;}
.composer .q-field__control:hover{border-color:#3a4a40!important;}
.composer .q-field--focused .q-field__control{border-color:var(--amber-deep)!important;}
.composer .q-field__native,.composer textarea{color:var(--paper)!important;font-family:"IBM Plex Sans",sans-serif!important;font-size:13px!important;line-height:1.4!important;resize:none;max-height:140px;}
.composer textarea::placeholder,.composer .q-field__native::placeholder{color:#5f6d64!important;}
.send{height:44px;padding:0 16px;border-radius:9px;border:1px solid var(--amber-deep);background:#241C12;color:var(--amber);font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.04em;cursor:pointer;transition:background .15s,border-color .15s;}
.send:hover{background:#2e2317;border-color:var(--amber);}
.hint{font-family:"IBM Plex Mono",monospace;font-size:10px;color:#5f6d64;padding:0 20px 12px;display:flex;gap:14px;flex-wrap:wrap;}
.hint .esc{color:var(--rust);}

/* tray — the signature: full-height ruler edge */
.tray{background:var(--panel);border-left:1px solid #0C100D;display:flex;flex-direction:column;min-height:0;position:relative;}
/* minor ticks — frequent, thin */
.tray::before{content:"";position:absolute;left:8px;top:0;bottom:0;width:2px;background:repeating-linear-gradient(to bottom,var(--rule) 0 2px,transparent 2px 14px);pointer-events:none;}
/* major ticks — every 70px, wider, brighter */
.tray::after{content:"";position:absolute;left:4px;top:0;bottom:0;width:10px;background:repeating-linear-gradient(to bottom,#4a564d 0 1px,transparent 1px 70px);pointer-events:none;}
.tray-head{padding:13px 16px 11px 22px;border-bottom:1px solid #0C100D;display:flex;flex-direction:column;gap:8px;position:relative;z-index:1;background:var(--panel);}
.tray-title{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#cdd3cb;}
.guard{display:inline-flex;align-items:center;gap:6px;align-self:flex-start;font-family:"IBM Plex Mono",monospace;font-size:9px;letter-spacing:.1em;color:var(--sage);background:#1c2a1e;border:1px solid var(--sage-deep);padding:3px 7px;border-radius:3px;}
.guard::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--sage);box-shadow:0 0 6px var(--sage);}
.tree{flex:1;overflow:auto;padding:10px 16px 14px 22px;font-family:"IBM Plex Mono",monospace;font-size:11.5px;color:#9aa49b;position:relative;z-index:1;}
.tree .d{color:#6f7d74;}
.tree .f{color:#cdd3cb;padding:1px 0;}
.tree .f.new{color:var(--amber);background:rgba(224,164,88,.10);border-radius:3px;margin:0 -6px;padding:1px 6px;}
.tree .f.new::after{content:" new";font-size:8.5px;color:var(--amber-deep);letter-spacing:.08em;text-transform:uppercase;}
.tray-foot{border-top:1px solid #0C100D;padding:10px 16px 10px 22px;font-family:"IBM Plex Mono",monospace;font-size:10px;color:#6f7d74;display:flex;justify-content:space-between;position:relative;z-index:1;background:var(--panel);}
.tray-foot .used{color:var(--sage);}

/* responsive — narrow collapses, wide stays disciplined */
@media (max-width:1100px){.body{grid-template-columns:196px 1fr 208px;}}
@media (max-width:900px){.body{grid-template-columns:1fr;}.rail,.tray{display:none;}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}}
</style>
"""

THEME_BG = THEME["bg"]  # 供 ui_desktop 设 body 背景