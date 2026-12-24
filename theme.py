"""All MigrateCheck presentation styles live here."""

import streamlit as st


def apply_theme() -> None:
    st.html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&display=swap');

:root {
  --night:#090D10; --field:#10161C; --white:#F8FAFC; --muted:#94A3B8;
  --blue:#38B6FF; --green:#00C264; --red:#FF3B3B;
  --line:#213441; --syne:'Syne',sans-serif;
  --glow:0 0 12px #38B6FF, 0 0 32px rgba(56,182,255,.5);
}
html, body, #root, .stApp, .stMain, [data-testid="stHeader"],
[data-testid="stBottom"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"], [data-testid="stAppViewContainer"] {
  background:var(--night)!important; color:var(--white); color-scheme:dark;
}
[data-testid="stHeader"] {display:none!important}
[data-testid="stToolbar"] {display:none}
.stApp, .stApp :is(h1,h2,h3,h4,p,li,button,textarea,input,pre,code,summary),
.stApp [data-testid="stText"] * {font-family:var(--syne)!important}
.stMainBlockContainer,[data-testid="stBottomBlockContainer"] {
  max-width:1090px; padding:2rem clamp(16px,5vw,60px); margin:auto;
}
.stMainBlockContainer {padding-bottom:5rem}
.stApp :is(h1,h2,h3),.wordmark {
  color:var(--white);font-weight:700;text-transform:uppercase;text-shadow:var(--glow);
}
.brand {display:flex;align-items:center;gap:14px;font-size:18px;font-weight:700}
.brand i {width:19px;height:19px;flex:none;transform:rotate(45deg);border:2px solid var(--blue);
  box-shadow:4px 4px 0 -1px var(--night),5px 5px 0 var(--blue);margin:0 4px 4px}
.st-key-reset button {float:right;border-radius:40px;border:1px solid var(--blue);
  color:var(--white);background:var(--night);padding:.55rem 1.1rem}
.st-key-reset button p {font-size:14px;font-weight:600;white-space:nowrap}
.st-key-reset button:hover {color:var(--white);background:#102331}
[data-testid="stHorizontalBlock"]:has(.st-key-reset) {flex-wrap:nowrap;gap:8px}
[data-testid="stHorizontalBlock"]:has(.st-key-reset) > div {min-width:0!important}
[data-testid="stColumn"]:has(.st-key-reset) {flex:0 0 auto!important;width:auto!important}

/* The title scales with the available space inside the hero. */
.hero {container-type:inline-size;background:var(--night);padding:clamp(40px,9vh,96px) 0 26px}
.hero h1,.wordmark {white-space:nowrap;letter-spacing:.18em}
.hero h1 {font-size:7vw;font-size:7.85cqw;line-height:1.2;margin:0;padding:22px 0 13px}
.wordmark {font-size:min(6vw,32px);padding:16px 0 0}
.hero p {color:var(--blue);font-size:clamp(17px,2vw,22px);margin:0}
.label,.examples {font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}
.label {color:var(--blue);display:flex;align-items:center;gap:12px}
.label:before {content:"";height:3px;width:32px;background:var(--blue)}
.examples {margin-top:18px;color:var(--muted)}
.notice {display:flex;align-items:center;gap:12px;font-size:14px;color:var(--muted);padding:10px 0}
.notice b,.source b,.workflow span {
  background:#0C1C27;border:1px solid #235476;border-radius:30px;
  color:var(--blue);font-size:13px;padding:4px 12px;white-space:nowrap;
}
.notice b {font-size:11px;letter-spacing:.12em;border-color:var(--blue)}

/* Both the welcome field and pinned conversation field. */
[data-testid="stChatInput"] {border:1px solid var(--blue)!important;border-radius:22px!important;
  padding:7px 10px;background:var(--field)!important;box-shadow:0 0 22px #38b6ff10}
[data-testid="stChatInput"] :is(div,textarea) {background:transparent!important;
  border-color:transparent!important;color:var(--white)!important}
[data-testid="stChatInput"] textarea::placeholder {color:var(--muted)!important;opacity:1}
[data-testid="stChatInput"]:focus-within {box-shadow:0 0 16px #38b6ff40}
[data-testid="stChatInputSubmitButton"] {border-radius:50%!important;width:38px!important;
  height:38px!important;background:var(--blue)!important;color:var(--night)!important;opacity:1!important}

/* Native Streamlit buttons, with a different accent for each example. */
.st-key-guides {--accent:var(--blue)}
.st-key-assess {--accent:var(--green)}
.st-key-rules {--accent:var(--red)}
:is(.st-key-guides,.st-key-assess,.st-key-rules) button {
  display:flex!important;align-items:flex-start;position:relative;text-align:left;min-height:170px;padding:22px;
  color:var(--white);background:var(--night);border:1px solid var(--line);border-radius:16px;
}
:is(.st-key-guides,.st-key-assess,.st-key-rules) button:hover {
  border-color:var(--accent);background:var(--field);color:var(--white)
}
:is(.st-key-guides,.st-key-assess,.st-key-rules) button :is(div,p) {width:100%;justify-content:flex-start}
:is(.st-key-guides,.st-key-assess,.st-key-rules) button p {
  text-align:left;white-space:normal!important;line-height:1.45;font-size:16px
}
:is(.st-key-guides,.st-key-assess,.st-key-rules) strong {
  display:block;padding-right:48px;color:var(--accent);font-size:18px;font-weight:700
}
:is(.st-key-guides,.st-key-assess,.st-key-rules) strong:before {
  content:"→";position:absolute;right:20px;top:24px;text-align:center;width:42px;border:1px solid;
  border-radius:20px;font:20px/22px sans-serif;
}
:is(.st-key-guides,.st-key-assess,.st-key-rules) strong:after {
  content:"";display:block;width:24px;height:3px;margin:17px 0;background:var(--accent);border-radius:4px
}

/* Replies, sources, trace and approval controls. */
[data-testid="stChatMessage"],[data-testid="stExpander"] details {
  border:1px solid var(--line);border-radius:16px;background:var(--night);
}
[data-testid="stChatMessage"] {padding:20px}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {background:var(--field)}
.stApp [data-testid="stText"] {font:16px/1.65 var(--syne);color:var(--white);white-space:pre-wrap}
.stApp [data-testid="stMarkdownContainer"] strong {color:var(--blue)}
.stApp :is(.st-key-assess,.st-key-rules,.st-key-guides) button strong {color:var(--accent)}
.source,.workflow {display:flex;align-items:center;flex-wrap:wrap;gap:10px;color:var(--muted)}
.source {border-top:1px solid var(--line);padding:14px 0 2px;font-size:14px}
.source strong {color:var(--white);margin-right:auto;font-size:16px}
[data-testid="stExpander"] summary {background:var(--night)!important;color:var(--white)}
.workflow span {white-space:normal;overflow-wrap:anywhere}
.stApp [data-testid="stAlert"] [role="alert"] {
  background:var(--field);color:var(--white);border-left:3px solid var(--blue)
}
.stApp [data-testid="stAlert"] [role="alert"]:has([data-testid*="Error"]) {border-color:var(--red);background:#200f13}
.stApp [data-testid="stAlert"] [role="alert"]:has([data-testid*="Success"]) {border-color:var(--green)}
.stApp :is(.st-key-btn_approve,.st-key-btn_reject) button {
  border-radius:40px;color:var(--night);background:var(--action);border:1px solid var(--action);padding:.8rem
}
.st-key-btn_approve {--action:var(--green)}
.st-key-btn_reject {--action:var(--red)}
:is(.st-key-btn_approve,.st-key-btn_reject) button p {font-weight:700}
:is(.st-key-btn_approve,.st-key-btn_reject) button:hover {filter:brightness(1.15)}
@media(max-width:850px) {
  .stMainBlockContainer {padding-top:1.3rem}
  .brand {font-size:14px;gap:8px}
  .brand i {height:14px;width:14px}
  .st-key-reset button {padding:.35rem .65rem}
  .st-key-reset button p {font-size:12px}
  .notice {align-items:flex-start;flex-direction:column;gap:6px}
  :is(.st-key-guides,.st-key-assess,.st-key-rules) button {min-height:0;padding:17px}
  :is(.st-key-guides,.st-key-assess,.st-key-rules) strong:after {margin:10px 0}
  :is(.st-key-guides,.st-key-assess,.st-key-rules) strong:before {top:18px;right:16px}
}
</style>
""")

