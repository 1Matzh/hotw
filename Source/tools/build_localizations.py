# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate and synchronize the offline language catalog used by the mod and Hub."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = [('en-US','English','en-US'),('de_DE','Deutsch','de-DE'),
             ('es_ES','Español (España)','es-ES'),('es_419','Español (Latinoamérica)','es-419'),
             ('fr_FR','Français','fr-FR'),('ja_JP','日本語','ja-JP'),('ko_KR','한국어','ko-KR'),
             ('pl_PL','Polski','pl-PL'),('pt_BR','Português (Brasil)','pt-BR'),
             ('pt_PT','Português (Portugal)','pt-PT'),('ru_RU','Русский','ru-RU'),
             ('zh_Hans','简体中文','zh-CN'),('zh_Hant','繁體中文','zh-TW')]
ORDER = ['de_DE','es_ES','fr_FR','ja_JP','ko_KR','pl_PL','pt_BR','ru_RU','zh_Hans','zh_Hant']


def build():
    messages={code:{} for code,_,_ in LANGUAGES}
    for source in sorted((ROOT/'localization').glob('*.tsv')):
        for number,row in enumerate(source.read_text(encoding='utf-8').splitlines(),1):
            if not row or row.startswith('#'):continue
            columns=row.split('|')
            assert len(columns)==11,(source.name,number,len(columns))
            english,*translations=columns
            for code,translation in zip(ORDER,translations):
                assert translation.strip(),(source.name,number,code)
                assert english not in messages[code],('Duplicate',english)
                messages[code][english]=translation
    for base,variant in [('es_ES','es_419'),('pt_BR','pt_PT')]:
        messages[variant]=dict(messages[base])
    # Regional terms; proper names and on-disk folder names are never translated.
    replacements={'pt_PT':{'arquivo':'ficheiro','Arquivo':'Ficheiro','tela':'ecrã','Tela':'Ecrã',
                          'salvas':'guardadas','salvos':'guardados','salva':'guardada','salvo':'guardado',
                          'Salvas':'Guardadas','Salvos':'Guardados','Salva':'Guardada','Salvo':'Guardado',
                          'salvar':'guardar','Salvar':'Guardar','Salve':'Guarde','salve':'guarde',
                          'Baixar':'Descarregar','Baixando':'A descarregar','baixar':'descarregar',
                          'câmera':'câmara','Gerencie':'Gira','usuário':'utilizador'},
                  'es_419':{'ordenador':'computadora','Descargar':'Descargar'}}
    for code,changes in replacements.items():
        for key,value in messages[code].items():
            for old,new in changes.items():value=re.sub(r'\b'+re.escape(old)+r'\b',lambda _:new,value)
            messages[code][key]=value
    aliases=json.loads((ROOT/'localization/aliases.json').read_text(encoding='utf-8'))
    for code in messages:
        if code=='en-US':continue
        for key,target in aliases.items():
            assert target in messages[code],target
            messages[code][key]=messages[code][target]
    data={'schema':1,'languages':[{'value':code,'label':name,'locale':locale}for code,name,locale in LANGUAGES],'messages':messages}
    encoded=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    for path in [ROOT/'tools/hub/languages.json',ROOT/'mod/hotw/languages.json']:
        path.write_text(encoded,encoding='utf-8')
    print(f'{len(LANGUAGES)} languages; {len(messages[ORDER[0]])} translated messages per language')


if __name__=='__main__':build()
