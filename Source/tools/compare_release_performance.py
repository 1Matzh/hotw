# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Summarize only the validated fixed-camera release benchmarks."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
reports={}
for version in ('0.3.0','0.4.0'):
    for level in ('smallgrid','jungle_rock_island'):
        suffix='smallgrid' if level=='smallgrid' else 'jungle'
        files=sorted((ROOT/'experiments').glob(f'performance-{version}-fixed-{suffix}-*/result.json'))
        assert files,f'Missing {version} / {level}'
        path=files[-1];doc=json.loads(path.read_bytes())
        assert doc['success'] and doc['level']==level
        for mode,case in doc['scenarios'].items():
            assert case['camera']=='free' and abs(case['cameraFov']-60)<.01
            assert case['frames']['samples']>500
        reports[version,level]=(path,doc)

def delta(new,old):return (new/old-1)*100
def scenario(version,level,mode):return reports[version,level][1]['scenarios'][mode]
names={'smallgrid':'Small Grid','jungle_rock_island':'Jungle Rock Island'}
lines=['# Desempenho: 0.3.0 × 0.4.0 beta','',
 'Medição local em 23/10/2026: Ryzen 7 5700X3D, RTX 3070 de 8 GB, BeamNG 0.40.3, 3440 × 1440, DLSS a 0,67. As opções gráficas do usuário foram mantidas; apenas VSync e limite de FPS foram desativados temporariamente.','',
 'Mesmo Scintilla, piloto padrão, posição e orientação do carro, câmera relativa ao volante e FOV de 60°. O carro fica estacionado com a transmissão travada enquanto o roteiro movimenta volante e pedais. A cabeça fica oculta nas duas versões, como na primeira pessoa. Cada condição tem oito segundos de estabilização e trinta segundos medidos, depois do carregamento. Os números não incluem troca de personagem, importação de materiais ou uma bateria de trocas de marcha.','',
 '| Mapa | Motion blur | FPS 0.3.0 | FPS 0.4.0 | Diferença |',
 '|---|---|---:|---:|---:|']
summary=[]
for level in names:
    for mode,label in [('no_blur','Desligado'),('blur','Ligado; máscara ativa na 0.4.0')]:
        a=scenario('0.3.0',level,mode);b=scenario('0.4.0',level,mode)
        old_cam=a['cameraLocal'];new_cam=b['cameraLocal']
        assert max(abs(x-y)for x,y in zip(old_cam,new_cam))<.01,'Camera positions differ'
        change=delta(b['fps'],a['fps'])
        lines.append(f"| {names[level]} | {label} | {a['fps']:.1f} | {b['fps']:.1f} | {change:+.1f}% |")
        summary.append({'level':level,'mode':mode,'baselineFps':a['fps'],'currentFps':b['fps'],'percentChange':change})
lines+=['','O terceiro trecho mantém o motion blur ligado e desliga apenas a máscara da 0.4.0. Isso estima o custo adicional da correção no mesmo processo; não é um jogo limpo sem o mod. Na 0.3.0, que não tem essa máscara, o trecho funciona como repetição de controle.','',
 '| Mapa | 0.4.0 com máscara | 0.4.0 sem máscara | Custo da máscara em FPS |',
 '|---|---:|---:|---:|']
for level in names:
    on=scenario('0.4.0',level,'blur')['fps'];off=scenario('0.4.0',level,'blur_no_mask')['fps']
    lines.append(f'| {names[level]} | {on:.1f} | {off:.1f} | {delta(on,off):+.1f}% |')
lines+=['','Tempos em milissegundos, com motion blur ligado:','',
 '| Mapa / versão | Lua do mod por quadro | LuaGC médio do jogo | P99 do quadro | Pior quadro | Quadros >25 ms |',
 '|---|---:|---:|---:|---:|---:|']
for level in names:
    for version in ('0.3.0','0.4.0'):
        s=scenario(version,level,'blur')
        lines.append(f"| {names[level]} / {version} | {s['costs']['totalRender']['mean']:.3f} | {s['phases']['LuaGC']['mean']:.3f} | {s['frames']['p99']:.2f} | {s['frames']['max']:.2f} | {len(s['slowFrames'])} |")
lines+=['','O tempo de Lua do mod é medido com cronômetros em torno de suas funções; LuaGC e LuaPre pertencem ao jogo inteiro. As medições aninhadas não devem ser somadas. Diferenças pequenas de FPS podem incluir variação entre execuções. As amostras curtas verificam o comportamento durante esses trechos e não substituem um teste de horas nem representam todos os personagens e veículos.','',
 'Foram descartadas as rodadas exploratórias com nomes `release-*`: nelas a câmera/posição não tinham verificação contínua. Só as rodadas `fixed-*`, com câmera, FOV, movimento do carro e ativação da máscara validados, entram nas tabelas.','',
 'Resultados completos:','']
for (version,level),(path,doc)in reports.items():
    lines.append(f'- {version}, {names[level]}: [{path.parent.name}]({path.as_posix()})')
lines+=['','Pacotes medidos (SHA-256):','']
for version in ('0.3.0','0.4.0'):
    path=ROOT.parent/'Dist'/f'hotw-{version}.zip'
    lines.append(f'- `{path.name}`: `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
out=ROOT/'docs/PERFORMANCE-0.3.0-vs-0.4.0.md'
out.write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps(summary,indent=2));print(out)
