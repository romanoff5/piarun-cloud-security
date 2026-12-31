"""The style of the page. The security policy of the page names its hash, so no other style is used."""

STYLE = """
:root { color-scheme: light dark; --line: #8884; --soft: #8881; --danger: #b3261e; --warning: #8a5300; --quiet: #5f6368; }
@media (prefers-color-scheme: dark) { :root { --danger: #ff8a80; --warning: #ffc46b; --quiet: #b0b5ba; } }
* { box-sizing: border-box; }
body { font: 15px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 78rem; padding: 0 1rem 4rem; }
h1 { font-size: 1.6rem; } h2 { border-bottom: 1px solid var(--line); margin-top: 2.5rem; padding-bottom: .3rem; }
h3 { font-size: 1rem; display: inline; margin: 0; }
nav { background: Canvas; border-bottom: 1px solid var(--line); padding: .5rem 0; position: sticky; top: 0; }
nav a { display: inline-block; margin-right: 1rem; }
.skip { left: -99rem; position: absolute; } .skip:focus { left: 1rem; }
.scroll { overflow-x: auto; } table { border-collapse: collapse; width: 100%; }
th, td { border-bottom: 1px solid var(--line); padding: .35rem .6rem; text-align: left; vertical-align: top; }
td, dd, li, code, pre { overflow-wrap: anywhere; }
code, pre { font: .85rem/1.45 ui-monospace, monospace; }
pre { background: var(--soft); margin: .3rem 0; padding: .5rem; white-space: pre-wrap; }
details { border: 1px solid var(--line); border-radius: .4rem; margin: .5rem 0; padding: .5rem .8rem; }
summary { cursor: pointer; } :focus-visible { outline: 3px solid Highlight; outline-offset: 2px; }
.mark { border: 1px solid; border-radius: .3rem; font-size: .8rem; font-weight: 600; margin-right: .4rem; padding: 0 .4rem; }
.danger { color: var(--danger); } .warning, .incomplete, .unknown { color: var(--warning); } .quiet { color: var(--quiet); }
.notice { border-left: .3rem solid var(--warning); background: var(--soft); padding: .6rem 1rem; }
dl { display: grid; grid-template-columns: max-content 1fr; gap: .2rem 1rem; } dd { margin: 0; }
@media print { nav { display: none; } details { break-inside: avoid; } }
"""
