"""Prova del riempimento su un accesso in due pagine (pagina e browser finti). Dalla radice: python3 tools/prova_due_pagine.py"""
from playwright.sync_api import sync_playwright
import os
D=os.path.abspath('live/config/includes.chroot_after_packages/usr/share/sofios/estensione-password')+'/'
finto='''window.msg=[]; window.ascolta=null; window.browser={runtime:{getURL:x=>x,onMessage:{addListener:f=>window.ascolta=f},sendMessage:m=>{msg.push(m);return Promise.resolve({ok:false})}}};'''
with sync_playwright() as p:
    b=p.chromium.launch()
    for nome,html in (("pagina 1",'<form><input autocomplete="username" id="u"></form>'),("pagina 2",'<form onsubmit="return false"><input type="password" id="p"><button>ok</button></form>')):
        g=b.new_page(); g.set_content(html); g.evaluate(finto); g.add_script_tag(path=D+'contenuto.js')
        g.evaluate("ascolta({op:'riempi',utente:'luca@x.it',password:'segreta'})")
        print(nome, g.evaluate("[...document.querySelectorAll('input')].map(i=>i.value)"), g.evaluate("document.querySelectorAll('.cassaforte-pulsante').length"), g.evaluate("msg.map(m=>m.op)"))
        if nome=="pagina 2":
            g.click('button'); print("salvataggio:", g.evaluate("msg.map(m=>m.op)"))
    b.close()
