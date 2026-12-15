"""Puts data/properties.json into template.html and writes index.html (one file, no server needed)."""
t=open('template.html',encoding='utf-8').read(); d=open('data/properties.json',encoding='utf-8').read().replace('</','<\\/')
open('index.html','w',encoding='utf-8').write(t.replace('/*DATA*/',d)); print('index.html written')
