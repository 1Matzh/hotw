# Investigação de LuaGC e LuaPre na 0.3.0

Em 19/10/2026, a investigação partiu do relato de travadas a cada 2–3 segundos
na 0.2.2. Todo o trabalho e as alterações desta investigação pertencem à 0.3.0;
o pacote publicado da 0.2.2 permanece intacto.

## O que foi encontrado

A busca de geometria dos pedais já não participa do fluxo atual: o profiler
registrou zero chamadas de descoberta. Também não há gravação periódica de
diagnóstico. Entretanto, a amostragem interpolada da animação e as matrizes do
esqueleto criavam muitas tabelas Lua por frame. Aumentar o FPS aumenta essa
taxa de alocação, portanto o alívio relatado ao limitar a 75 FPS é compatível
com esse mecanismo. Isso não prova que todos os picos relatados tenham a mesma
causa, nem que o custo global de LuaGC seja exclusivamente deste mod.

## Correção

- A renderização reutiliza um workspace de amostragem, matrizes globais e
  matrizes locais, pertencente ao personagem/asset atual.
- A interpolação conserva a matemática anterior, incluindo inversas afins,
  rotação interpolada e referências do editor. Seus temporários podem ser
  reutilizados sem criar novas tabelas para cada osso.
- Os últimos valores enviados ao modelo nativo ficam em cópias separadas:
  alterar o buffer de cálculo não pode esconder uma mudança de pose.
- Ferramentas e diagnósticos que não fornecem um workspace continuam recebendo
  poses independentes. Trocar personagem/asset descarta o workspace antigo.
- A animação continua em todos os frames. Não foi alterada a configuração do
  coletor de lixo do jogo nem adicionado um `collectgarbage` no runtime.

## Comparativo no BeamNG 0.40

Jungle Rock Island, Original Driver, Scintilla estacionada, direção e pedais
variando durante 45 segundos por execução. Mesmas opções gráficas, com VSync
original. Foram 3.288 amostras antes e 3.248 depois.

| Medida | Antes | Depois |
| --- | ---: | ---: |
| Alocação observada da pose por chamada | 116,02 KiB | 21,99 KiB |
| Alocação observada do render do mod por chamada | 146,60 KiB | 52,54 KiB |
| Lua da pose, média | 0,493 ms | 0,176 ms |
| Lua de render do mod, p99 | 4,265 ms | 2,316 ms |
| LuaGC global do jogo, média | 0,350 ms | 0,138 ms |
| LuaGC global do jogo, p99 | 2,641 ms | 0,729 ms |
| LuaPre global do jogo, p99 | 4,559 ms | 2,559 ms |

As alocações usam diferenças de `collectgarbage('count')` e descartam diferenças
negativas quando há coleta; são estimativas, e as seções aninhadas não devem
ser somadas. Os tempos globais incluem outros sistemas e mods. O maior pico
isolado de LuaGC foi 4,122 ms antes e 5,663 ms depois: houve melhora de média e
p99, mas esse teste não demonstra eliminação de todos os picos. Os intervalos
de `dtReal` não substituem a medição de tempo real entre frames.

Mãos, tornozelos e joelhos nativos, contato dos pés, debug sob demanda e reset
sem reconstrução do personagem passaram nas duas execuções.

Evidências locais, fora do ZIP e do Git:

- `Source/experiments/performance-0.3.0-gc-baseline-20261019-144642/result.json`
- `Source/experiments/performance-0.3.0-gc-reuse-20261019-145304/result.json`

### Comparação ativa/desativada em Jungle Rock Island

Na mesma sessão, com limite solicitado de 100 FPS e VSync desligado, a máquina
entregou aproximadamente 65–67 FPS nas opções gráficas atuais. Portanto essa
rodada não é uma validação de 100 FPS efetivamente atingidos.

| Medida | Ativo | Desativado após carregar |
| --- | ---: | ---: |
| LuaPre global, média | 1,232 ms | 0,236 ms |
| LuaGC global, média | 0,135 ms | 0,014 ms |
| LuaGC global, p99 | 0,593 ms | 0,065 ms |
| Intervalo real entre frames, p99 | 18,345 ms | 17,850 ms |
| Maior intervalo real | 253,381 ms | 66,245 ms |

O pico isolado de 253 ms não pode ser atribuído à coleta de lixo só com esses
agregados; LuaGC teve máximo de 5,010 ms e LuaPre de 8,075 ms na janela ativa.
Não interpretar a melhora no p99 como ausência de qualquer travada. O profiler
passou a registrar eventos acima de 25 ms com horário e fases Lua para permitir
analisar recorrência em novas medições.

Evidência: `Source/experiments/performance-0.3.0-gc-100fps-comparison-20261019-145841/result.json`.

### Validação efetiva a 100 FPS em Smallgrid

Para tirar o limite de desempenho do cenário pesado, foi feita outra comparação
no Smallgrid, mantendo as opções gráficas, desligando VSync e solicitando limite
de 100 FPS somente durante o teste. Cada janela teve 4.500 frames em 45 segundos.

| Intervalo real entre frames | Ativo | Desativado após carregar |
| --- | ---: | ---: |
| Média | 10,001 ms | 10,001 ms |
| p99 | 10,245 ms | 10,270 ms |
| Máximo | 13,795 ms | 13,642 ms |
| Eventos acima de 25 ms | 0 | 0 |

Com o mod ativo, LuaGC global teve média de 0,135 ms e p99 de 0,642 ms;
LuaPre global teve média de 1,103 ms e p99 de 2,500 ms. A coleta ainda tem
custo e picos isolados (máximo de 4,628 ms), mas nessa janela não houve o padrão
de travadas relatado nem perda da cadência de 100 FPS. Não extrapolar 45 segundos
com um personagem para todos os computadores, mapas, personagens ou combinações
de mods. A confirmação dos jogadores que relataram o problema continua útil.

Pose nativa e reset passaram; as configurações e o ZIP anterior foram restaurados.
Evidência: `Source/experiments/performance-0.3.0-gc-100fps-smallgrid-20261019-150435/result.json`.

Build validada: `Dist/handsonthewheel-beta-0.3.0.zip`, SHA-256
`9816C33F137C156082E5F68BA5CB2B2DCFF57D142D925A53298B65BF5BC9DC99`.

## Validação e reprodução

`test_pose_workspace.py` compara 240 poses reutilizáveis com snapshots
independentes, incluindo movimento do Body, pés, cabeça e amostras fracionárias,
além de alterações de ângulo/sliders no editor. Em LuaJIT isolado, com GC
temporariamente parado somente no teste, a pose sem pés/cabeça caiu de cerca de
121 KiB para 8 KiB por chamada. Isso não é a alocação do renderer completo.

Também passaram `test_pose_math.py`, `test_full_body_rig.py`,
`test_pedal_pose.py`, `test_head_look.py`, `test_clip_ik.py`,
`test_animated_actor.py`, `test_hand_body_anchor.py`, `test_runtime.py` e
`test_idle_reporting.py`.

Para instrumentar a build atual:

```powershell
python Source/tests/build_performance.py Dist/handsonthewheel-beta-0.3.0.zip
./Source/tests/Run-Performance.ps1 -Variant 0.3.0-gc -Fps 100 -Compare
```

O modo `Compare` mede 45 segundos ativos e 45 segundos desativados na mesma
sessão, com cinco segundos de acomodação. Registra os tempos globais de LuaGC,
LuaPre e Lua e também intervalos reais com `hptimer`. A comparação é com HOTW
desativado depois de carregado, não com uma instalação limpa sem o mod. Nesse
teste, VSync é temporariamente desligado e o limite é 100 FPS; o runner restaura
o ZIP e os arquivos de configuração originais ao terminar. O profiler fica
somente no pacote temporário de teste.
