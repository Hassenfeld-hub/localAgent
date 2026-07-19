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
.nicegui-content, .nps-content{background:var(--bg)!important;color:var(--paper)!important;font-family:"IBM Plex Sans",system-ui,sans-serif;}
.win{display:grid;grid-template-rows:auto 1fr;height:100vh;}
.head{display:flex;align-items:center;gap:10px;padding:10px 16px;background:#0E1310;border-bottom:1px solid #000;}
.head .brand{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--amber);font-weight:500;}
.head .meta{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#7d8a82;margin-left:auto;}
.body{display:grid;grid-template-columns:208px 1fr 248px;min-height:0;}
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
.chat{display:flex;flex-direction:column;min-height:0;background:var(--bg);}
.chat-head{padding:12px 20px;border-bottom:1px solid #0C100D;display:flex;align-items:baseline;gap:10px;}
.chat-head h1{margin:0;font-size:15px;font-weight:600;}
.chat-head .meta{font-family:"IBM Plex Mono",monospace;font-size:10.5px;color:#6f7d74;}
.scroll{flex:1;overflow:auto;padding:18px 20px 8px;display:flex;flex-direction:column;gap:14px;}
.msg{display:flex;flex-direction:column;max-width:78%;}
.msg.user{align-self:flex-end;align-items:flex-end;}
.msg.agent{align-self:flex-start;}
.bubble{padding:11px 14px;border-radius:10px;font-size:13.5px;line-height:1.55;white-space:pre-wrap;word-break:break-word;}
.msg.user .bubble{background:#241C12;color:#F0E3CC;border:1px solid var(--amber-deep);border-bottom-right-radius:3px;}
.msg.agent .bubble{background:var(--paper);color:var(--ink);border-bottom-left-radius:3px;}
.who{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.1em;text-transform:uppercase;color:#6f7d74;margin-bottom:5px;padding:0 2px;}
.msg.user .who{color:var(--amber-deep);}
.steps{display:flex;flex-direction:column;gap:8px;margin:2px 0 2px 14px;position:relative;padding-left:14px;}
.steps::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--rule);}
.step{position:relative;display:flex;flex-direction:column;gap:6px;background:var(--panel);border:1px solid #2a342d;border-radius:7px;padding:9px 11px 9px 30px;}
.step .n{position:absolute;left:-7px;top:9px;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;background:var(--bg);color:var(--amber);border:1px solid var(--amber-deep);border-radius:9px;padding:1px 5px;}
.step .tname{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--sage);}
.step .tname.err{color:var(--rust);}
.step .io{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;font-family:"IBM Plex Mono",monospace;font-size:10.5px;}
.step .io .k{color:#6f7d74;}
.step .io .v{color:#cdd3cb;white-space:pre-wrap;word-break:break-all;}
.composer{border-top:1px solid #0C100D;padding:12px 20px 14px;display:flex;gap:10px;align-items:flex-end;background:var(--bg);}
.composer textarea{flex:1;resize:none;height:44px;background:var(--panel);border:1px solid var(--rule);border-radius:9px;color:var(--paper);padding:12px 13px;font-family:"IBM Plex Sans",sans-serif;font-size:13px;line-height:1.4;}
.send{height:44px;padding:0 16px;border-radius:9px;border:1px solid var(--amber-deep);background:#241C12;color:var(--amber);font-family:"IBM Plex Mono",monospace;font-size:12px;cursor:pointer;}
.tray{background:var(--panel);border-left:1px solid #0C100D;display:flex;flex-direction:column;min-height:0;position:relative;}
.tray-head{padding:13px 16px 11px 20px;border-bottom:1px solid #0C100D;display:flex;flex-direction:column;gap:8px;}
.tray-title{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#cdd3cb;}
.guard{display:inline-flex;align-items:center;gap:6px;align-self:flex-start;font-family:"IBM Plex Mono",monospace;font-size:9px;letter-spacing:.1em;color:var(--sage);background:#1c2a1e;border:1px solid var(--sage-deep);padding:3px 7px;border-radius:3px;}
.guard::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--sage);box-shadow:0 0 6px var(--sage);}
.ruler{position:absolute;left:8px;top:60px;bottom:50px;width:2px;background:repeating-linear-gradient(to bottom,var(--rule) 0 10px,transparent 10px 16px);pointer-events:none;}
.tree{flex:1;overflow:auto;padding:10px 16px 14px;font-family:"IBM Plex Mono",monospace;font-size:11.5px;color:#9aa49b;}
.tree .d{color:#6f7d74;}
.tree .f{color:#cdd3cb;padding:1px 0;}
.tree .f.new{color:var(--amber);background:rgba(224,164,88,.10);border-radius:3px;margin:0 -6px;padding:1px 6px;}
.tray-foot{border-top:1px solid #0C100D;padding:10px 16px;font-family:"IBM Plex Mono",monospace;font-size:10px;color:#6f7d74;display:flex;justify-content:space-between;}
.tray-foot .used{color:var(--sage);}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}}
</style>
"""

THEME_BG = THEME["bg"]  # 供 ui_desktop 设 body 背景