# Hands on the Wheel — 0.3.0 beta

Autor do mod: **1Matzh**. Modelos adicionais: **taikoro3**.
Pacote de desenvolvimento/revisão: `Dist/handsonthewheel-beta-0.3.0.zip`.

Compatibilidade com a atualização 0.40, ocultação do ocupante oficial e investigação de motion blur: [BEAMNG-0.40.md](BEAMNG-0.40.md). O motion blur ainda está pendente de correção no renderer; não anunciar como resolvido.

Banco/cabine suspensos, estabilidade das mãos e novas calibrações do Percheron: [BANCO-E-VOLANTE-0.3.0.md](BANCO-E-VOLANTE-0.3.0.md).

Investigação de travadas periódicas, alocação de memória por frame e comparação de LuaGC/LuaPre: [DESEMPENHO-LUAGC-0.3.0.md](DESEMPENHO-LUAGC-0.3.0.md).

## Interface

- Menu, metadados e logs indicam 0.3.0 beta.
- Abas Body, Hands, Feet, Character e Debug.
- Character contém sete cartões: piloto original, Ada Wong, Brian O'Conner, Dummy Robot, James Bond, Rinoa e T-800 Terminator. Os nomes completos seguem `assets/ac_characters/info.txt`.
- Cada cartão mostra a imagem do próprio modelo, seu nome e autor. O selecionado tem borda laranja e marca de confirmação. Os seis modelos adicionais recebem crédito individual de taikoro3; o piloto original, proveniente do SDK do Assetto Corsa, recebe crédito de Kunos Simulazioni. O autor do mod permanece 1Matzh.
- A aba pode ser usada sem veículo. A seleção é salva globalmente e aplicada ao próximo veículo configurado. Salvar/cancelar uma edição ativa antes de trocar de personagem.
- Troca, conclusão e falhas usam notificações padronizadas do mod. Não há seções vazias para futuras customizações.

## Conferência no jogo

1. Testar cada personagem em um carro com volante/pedais preparados.
2. Girar o volante e acionar acelerador, freio e embreagem. Mãos e pontas dos pés devem acompanhar os contatos, mantendo o corpo no banco e a continuidade das mangas/pernas.
3. Olhar para baixo na câmera do motorista: sem cabeça, pescoço ou acessórios obstruindo a visão. Aberturas necessárias são fechadas, respeitando a geometria de cada roupa.
4. Trocar para câmera externa: cabeça e acessórios voltam conforme a preferência Head. O fechamento interno fica oculto.
5. Alternar Hands, Arms, Body e Head; trocar de personagem e conferir que as preferências foram mantidas.
6. Resetar o veículo, sair para caminhar e reentrar; não deve haver outro personagem, perda de contato ou recriação no reset.
7. Reabrir menu e reiniciar jogo; conferir seleção persistente, calibrações pessoais preservadas e retorno ao Original Driver.
8. Mover e girar Body, salvar, ajustar as duas mãos e salvar novamente. As mãos devem continuar no referencial do volante; só o corpo e a extensão dos braços acompanham Body. Ver [correção compartilhada com a 0.2.2](MAOS-E-CORPO-0.2.2.md).
9. No Bolide, abaixar o corpo e girar o volante para os dois lados. Os cotovelos devem aproximar a extensão máxima gradualmente, sem a troca instantânea para um braço reto. O teste de continuidade e o perfil de reprodução estão em `test_elbow_continuity.py` e `tests/fixtures/bolide_lowered_body.json`.

As malhas originais têm complexidades diferentes; Rinoa e T-800 são as opções mais detalhadas. Somente o personagem escolhido é importado. A troca pode precisar compilar o modelo, mas abrir a aba usa apenas miniaturas prontas. A preparação fixa dos binds é feita antes da build. A limpeza mantém apenas os arquivos temporários do ator atual em `temp/hotw/full-body`.

## Validação automática

- `Source/tests/test_characters.py`: sete modelos, nomes globais únicos, triângulos preservados, pesos normalizados, 55 ossos compartilhados, binds, materiais/texturas, miniaturas, contatos dos pés, escolha salva, falhas de importação/salvamento e retorno seguro.
- `Source/tests/test_leg_skin.py`, `test_neck_cover.py`, `test_full_body_rig.py` e `test_pedal_pose.py`: regressão do modelo original, continuidade da roupa, braços e pés.
- `Source/tests/preview_hand_ui.py` + botão Run interaction tests: componentes Vue reais com transporte Lua simulado; cartões/seleção e controles de calibração.
- `Source/tests/build_full_body_validation.py` e `Run-FullBodyValidation.ps1 -CharactersOnly`: importação nativa das sete opções, tornozelos/contatos, um ator, câmera, reset, animação de mãos reutilizada e um conjunto de temporários. O runner exige jogo fechado e restaura a build e as configurações ao terminar. Não produz capturas nessa modalidade.

A aprovação visual final de cabelo, roupas e acessórios em diferentes carros continua sendo parte da revisão manual.

## Otimizações incorporadas da 0.2.1

Esta build incorpora a correção da 0.2.1, que teve a melhora confirmada pelo jogador que relatou os picos de CPU em Jungle Rock Island. O relato dele descreve CPU estável abaixo de 10 ms e mínimos acima de 60 FPS no computador dele; esses números não são uma garantia para outras configurações.

- Composição e transformação relativa de matrizes calculadas diretamente, preservando a inversa completa para escala e cisalhamento e reduzindo tabelas temporárias.
- Esqueleto de debug e detalhes de diagnóstico calculados sob demanda. A pose exibida continua sendo a do frame atual; reset e troca de personagem invalidam o contexto anterior.
- Removidas as gravações automáticas de diagnóstico a cada cinco segundos. Para suporte, usar `extensions.hotw.writeRenderDiagnostics()` no console Lua GE.
- Assinatura dos pedais e presença de embreagem reaproveitadas enquanto a ligação ao veículo for válida; ajustes nulos evitam rotações redundantes. A seleção continua usando os contatos específicos do personagem atual.
- Consultas de visibilidade para o aviso de motion blur e para braços evitam reconstruir relatórios e reaplicar valores idênticos.

A animação continua sendo atualizada em todos os frames. A seleção, os créditos, os materiais e as calibrações dos sete personagens permanecem independentes das otimizações.

`test_pose_math.py` compara mil pares de matrizes afins com NumPy. `test_idle_reporting.py` cobre 120 segundos simulados sem gravações periódicas, mantendo a captura explícita. Rodar também `test_characters.py`, `test_full_body_rig.py`, `test_pedal_pose.py`, `test_animated_actor.py`, `test_pedal_targets.py`, `test_pedal_editor.py`, `test_runtime.py` e `test_clip_ik.py`.

Para medir no jogo: `build_performance.py Dist/handsonthewheel-beta-0.3.0.zip` e `Run-Performance.ps1 -Variant 0.3.0`. O pacote separado de instrumentação mede 45 segundos com Scintilla parada em Jungle Rock Island, direção e pedais variando. Depois verifica as transformações nativas das mãos, tornozelos e joelhos, os contatos dos pés, o debug e um reset. O runner restaura a instalação e as configurações anteriores; nenhum profiler entra no ZIP distribuído. Tempos de Lua do mod e intervalos globais entre frames são medidas diferentes, e não devem ser apresentados como tempo total de CPU da física/renderização.

### Resultado da integração — 16/10/2026

- Os dez testes locais listados acima passaram, incluindo os sete modelos e suas transações de seleção.
- `Run-FullBodyValidation.ps1 -CharactersOnly` passou com os sete personagens no motor: contatos dos pés, troca de câmera, reset sem recriação, preferências preservadas e apenas um conjunto de arquivos temporários do corpo. Evidência: `Source/experiments/fullbody-test-20261016-110025/hotw_full_body_test.json`.
- Perfil da 0.3.0 com Original Driver, 2486 amostras em Jungle Rock Island: Lua de renderização do mod com média de **1,347 ms**, p99 de **4,728 ms** e máximo de **6,845 ms**. Isso mantém o patamar medido na 0.2.1 para esse personagem. Não foi medido um comparativo antes/depois da 0.3.0 nem o desempenho de cada modelo adicional.
- O esqueleto de debug teve zero construções durante a amostra com debug desligado. Ao final, mãos, tornozelos, joelhos, contatos dos pés, debug sob demanda e reset passaram (`poseAndResetVerified: true`), mantendo uma construção do modelo.
- O intervalo global entre frames foi 18,102 ms em média, p99 de 18,331 ms e máximo de 18,359 ms nessa execução. Não comparar diretamente esses valores com rodadas de outros dias para atribuir diferenças de FPS ao mod.
- Evidência do perfil: `Source/experiments/performance-0.3.0-integrated-20261016-110417/result.json`. Esses diretórios de evidência são locais e ficam fora do Git e do ZIP distribuído.


## Histórico — busca original dos pedais com notificação

Este cenário registra a build anterior. Para o fluxo atual sem busca automática, usar a validação de referências diretas abaixo.

A interface anterior foi restaurada: Editing mode, grade e ajustes manuais, sem automático das mãos ou opções de ativação. Em um mod sem contatos conhecidos (Silvia S15 manual), confirmar que a descoberta começa sozinha e mostra o aviso de carregamento/possível queda de FPS. O aviso deve fechar ao terminar. Reset com cache não deve criar novo aviso ou reconstruir o personagem. Naquela revisão, a descoberta não gravava configurações pessoais.

Rodar `test_pedal_loading_notice.py`, `test_pedal_targets.py`, `test_pedal_editor.py`, `test_pedal_geometry.py`, `test_pedal_cleanup.py`, `test_foot_defaults.py` e `test_idle_reporting.py`. Validação no motor: `build_hand_anchor_validation.py ARQUIVO.zip --pedal-loading`, depois `Run-HandAnchorValidation.ps1 -Variant 0.3.0-original-pedal-discovery`. O runner restaura instalação e settings.

Validação nativa concluída: `Source/experiments/hand-anchor-0.3.0-original-pedal-discovery-20261016-234832/result.json` passou com a Silvia S15 manual. Os três contatos foram encontrados automaticamente; houve um aviso de busca e um fechamento. O reset manteve uma construção do personagem, contatos nativos corretos e nenhum novo aviso. Nenhuma calibração pessoal foi gravada. ZIP e settings anteriores foram restaurados pelo runner.


## Referências diretas dos pedais — 17/10/2026

O pé acompanha o prop animado, mesmo quando sua geometria não é reconhecida. Não existe busca nem salvamento automático. Os padrões conhecidos e as calibrações manuais continuam tendo prioridade. A origem do prop é um ponto inicial para ajuste, sem garantir alinhamento automático com a superfície da malha.

1. Carregar Rolls-Royce Ghost e Maserati Levante em LHD/RHD, sem calibrações pessoais para esses pedais.
2. Acelerar/frear e conferir que Feet permite selecionar e ajustar os dois pedais, sem aviso/fila de geometria.
3. Ajustar posição e rotação da ponta; confirmar que preview e Cancel não alteram o arquivo de settings.
4. Clicar Save; reabrir, resetar e trocar personagem. A ponta deve continuar acompanhando o mesmo prop com o offset salvo.
5. Testar a embreagem da Silvia S15 manual; em automáticos, o pé esquerdo deve ficar em descanso.

Rodar `test_pedal_targets.py`, `test_pedal_editor.py`, `test_foot_defaults.py`, `test_foot_controls.py`, `test_runtime.py` e `test_idle_reporting.py`. Validação no motor: `build_hand_anchor_validation.py ARQUIVO.zip --pedal-props` e `Run-HandAnchorValidation.ps1 -Variant 0.3.0-manual-pedal-props`. O runner restaura ZIP e settings; a revisão visual final fica com o autor.

Os SVGs próprios e a seta real do seletor foram validados no motor em `Source/experiments/hand-anchor-0.3.0-saved-pedals-icons-20261017-002707/result.json` (campo `ui`). A parte de salvamento automático daquele experimento foi retirada. O catálogo e as regras para novos desenhos estão em [ICONES-DA-INTERFACE.md](ICONES-DA-INTERFACE.md).


Resultado nativo final: `Source/experiments/hand-anchor-0.3.0-manual-pedal-props-20261017-013925/result.json` passou nos cinco casos. Houve zero buscas e zero medições de geometria. Cada caso manteve `pedals.json` byte a byte durante carregamento, condução e preview (`noAutomaticWrites: true`), salvou o ajuste somente em Save e o preservou após reset. A ponta coincidiu com o prop nativo mais o offset dentro de 3 mm; o tornozelo nativo coincidiu com a pose dentro de 2 mm. A troca para Brian também manteve o ajuste. A instalação e os settings anteriores foram restaurados.


## Personalização de cor

Clothing & accessories e Skin & hair têm seletores de cor e brilho separados. Apply color salva por personagem; Original restaura apenas o grupo escolhido. Escolher uma cor deve tingir também tecido cinza, sem precisar selecionar um modo de efeito. Não devem aparecer Hue shift, Colorize nem valores técnicos de matiz/intensidade. Dummy Robot e T-800 não expõem pele/cabelo.

Procedimento, arquivos e resultado nativo final em [CORES-DE-PERSONAGENS.md](CORES-DE-PERSONAGENS.md). Os sete personagens passaram nos testes de assets/rig; a interação e a separação dos grupos foram verificadas no BeamNG com Original Driver e Brian. A revisão visual dos demais modelos fica com o autor.

## Calibrações e interface — 18/10/2026

Foram importadas seis calibrações do autor em `feetDefaults.json.calibrations`: embreagem do Miramar; freio/embreagem do Pigeon; acelerador/freio/embreagem do Wigeon. Os padrões gerais de posição/rotação dos três pedais permanecem os mesmos. O arquivo do jogador tem prioridade, e Reset this pedal retorna à calibração incluída quando existir. Debug distingue Saved, Included e Not configured. O carregamento não copia esses padrões para os settings pessoais.

Importação de próximas calibrações: `export_pedal_calibrations.py --settings CAMINHO/pedals.json`. Esse comando valida e mescla perfis por veículo/malha/pedal, mantendo a pose base. `export_foot_defaults.py` atualiza a pose base sem apagar as calibrações específicas. `export_wheel_defaults.py --settings CAMINHO/wheels.json` incluiu `bx_steer_airbag` e `miramar_steer`, totalizando 22 configurações de volante.

Feet lista Left antes de Right e inicia pela embreagem quando ela está disponível ao abrir o painel; veículos sem embreagem continuam oferecendo apenas Right. A rotação do grid inverteu somente os sinais horizontal e vertical; posição e Twist mantêm os eixos anteriores. Os valores já salvos não foram transformados.

Conferir visualmente os ícones de Reset/Cancel/Save centralizados com intervalo uniforme, o círculo de cores sem arestas nos quatro extremos e Selected color em uma área separada. Durante Apply color não há mensagem nem porcentagem de progresso. A conferência local do círculo e da separação foi feita com os componentes Vue reais e transporte simulado; a revisão no jogo permanece com o autor.


## Arquivos independentes e Enhanced Interior Camera — 18/10/2026

A configuração atual usa `body.json` por diretório do veículo, `hands.json` por volante e `feet.json` por pedal. As referências a wheels.json/pedals.json nas validações históricas acima descrevem o formato anterior. Os arquivos antigos são migrados uma única vez, com cópias em `migration-backup/`. Padrões de corpo ficam em `hotw/bodyDefaults.json`; `handsDefaults.json` contém apenas L/R.

Testar `test_calibration_files.py`, `test_wheel_settings.py`, `test_pedal_editor.py` e `test_camera_visibility.py`. Verificar Save/Cancel/Reset de cada editor; outro volante no mesmo carro deve manter Body, e o mesmo volante em outro carro deve manter Hands sem transportar Body. Trocar de carro com o editor aberto invalida a sessão. Falha de gravação deve preservar os arquivos anteriores.

O mod instalado Enhanced Interior Camera registra `lua/ge/extensions/core/cameraModes/enhanceddriver.lua`. Em `driver` e `enhanceddriver`, ocultar cabeça/pescoço/gola e exibir a cobertura do tronco; ao voltar para orbit, restaurar a visibilidade externa. Os efeitos e as configurações do mod de câmera não são modificados.

Migração manual de desenvolvimento: `migrate_calibration_files.py --settings CAMINHO/settings/hotw` mostra a operação sem gravar. Acrescentar `--apply` aplica a migração usando as mesmas regras Lua do mod. Fechar o jogo antes da migração manual. As calibrações incluídas podem ser atualizadas por `export_wheel_defaults.py` (Hands), `export_body_defaults.py` (Body) e `export_pedal_calibrations.py` (Feet).


Validação nativa concluída em `Source/experiments/hand-anchor-0.3.0-separated-settings-enhanced-camera-20261018-210430/result.json`: `success: true`, `enhancedInterior: true`. Passaram os onze cenários de corpo/mãos, Save, reset, câmera Enhanced e retorno à câmera externa; o maior desvio medido da mão foi 0,107 mm. Houve uma construção do personagem. O runner restaurou a instalação e os settings anteriores.

## Calibrações, interface e movimento da cabeça — 19/10/2026

Importadas as poses Body de Moonhawk, Pigeon, SBR e caminhão (`us_semi`), mantendo Miramar: cinco padrões por veículo. Hands inclui agora LeGran e Moonhawk: 24 padrões por volante. Os arquivos pessoais têm prioridade e não são regravados pela importação dos padrões do pacote.

Os readouts de rotação usam `\u00b0` no código JavaScript para impedir o texto corrompido `Â°`. Adjustment e sua descrição recebem o mesmo estilo desativado da grade quando a edição está desligada, inclusive em Feet.

Executar `test_head_look.py`, `test_full_body_rig.py`, `test_hand_body_anchor.py`, `test_camera_visibility.py`, `test_wheel_settings.py`, `test_calibration_files.py` e `test_idle_reporting.py`. Para validar no motor, construir o ZIP e executar `build_hand_anchor_validation.py ARQUIVO.zip --head-look`, seguido de `Run-HandAnchorValidation.ps1 -Variant 0.3.0-head-look`. O teste gira a câmera interna, confere limites e transforms nativos da cabeça, verifica as mãos durante o movimento, a Enhanced Interior Camera e a cabeça olhando para a posição da câmera externa. Também compila e abre a interface real em Pausa → Mods → HOTW Settings para conferir os graus e o estado desativado de Body/Hands. A verificação de apresentação alterna os estados locais do componente; abrir/editar/fechar os editores é validado pela etapa Lua anterior. Assim a janela oculta não precisa executar as transições de pintura do navegador. O runner restaura a instalação e os settings anteriores.

Validação inicial: `Source/experiments/hand-anchor-0.3.0-head-look-at-camera-20261019-003917/result.json`, com `success: true`, `ui.degrees: true` e `ui.disabledAdjustment: true`. Passaram 21 verificações de poses/contatos, com uma construção do personagem e desvio máximo de mão de 0,122 mm. A cabeça acompanhou a visão nas câmeras internas e mirou a posição da câmera em orbit. Os testes de cálculo também passaram, incluindo estabilidade em diferentes taxas de quadros e preservação das outras cadeias do esqueleto.

Refinamento após feedback: compensar a inclinação original do osso para não acrescentar aproximadamente 16° para cima ao alvo da câmera. Em câmeras externas, manter repouso no cone traseiro e introduzir o acompanhamento gradualmente até as laterais. `test_head_look.py` cobre câmera nivelada, câmera acima, repouso atrás e pequenas oscilações à esquerda/direita da traseira. A etapa nativa usa posições controladas de câmera livre para testar nível, transição lateral, ambos os lados da traseira e alvo elevado, sem depender da transição própria de orbit.

Validação do refinamento: `Source/experiments/hand-anchor-0.3.0-head-rest-zone-final-20261019-005029/result.json`, `success: true`, 29 verificações, uma construção e desvio máximo de mão de 0,103 mm. Ambos os lados da traseira produziram yaw/pitch zero; o alvo frontal nivelado ficou com pitch aproximadamente zero e o alvo 10° acima produziu pitch de -10,01°. A transição lateral foi validada em 105° de azimute. Interface, câmera interna e Enhanced Interior Camera também passaram. Há uma regressão específica para o `vec3` FFI do jogo, que não aceita acessar campos opcionais como `weight`.

Ajuste posterior solicitado: manter esse comportamento, incluindo olhar para cima/baixo, e reduzir somente o limite lateral de ±75° para ±45°. A postura e os eixos existentes permanecem iguais. `test_head_look.py` passou com o novo limite, preservando pitch de 35° para cima/45° para baixo, repouso traseiro e suavização. O harness nativo foi atualizado para esperar 22,5° no meio da transição lateral; o relatório acima corresponde ao limite anterior.
