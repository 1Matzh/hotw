# Hands on the Wheel — 0.3.0 beta

Autor do mod: **1Matzh**. Modelos adicionais: **taikoro3**.
Pacote de desenvolvimento/revisão: `Dist/handsonthewheel-beta-0.3.0.zip`.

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


## Busca original dos pedais com notificação

A interface anterior foi restaurada: Editing mode, grade e ajustes manuais, sem automático das mãos ou opções de ativação. Em um mod sem contatos conhecidos (Silvia S15 manual), confirmar que a descoberta começa sozinha e mostra o aviso de carregamento/possível queda de FPS. O aviso deve fechar ao terminar. Reset com cache não deve criar novo aviso ou reconstruir o personagem. As configurações pessoais não devem ser gravadas pela descoberta.

Rodar `test_pedal_loading_notice.py`, `test_pedal_targets.py`, `test_pedal_editor.py`, `test_pedal_geometry.py`, `test_pedal_cleanup.py`, `test_foot_defaults.py` e `test_idle_reporting.py`. Validação no motor: `build_hand_anchor_validation.py ARQUIVO.zip --pedal-loading`, depois `Run-HandAnchorValidation.ps1 -Variant 0.3.0-original-pedal-discovery`. O runner restaura instalação e settings.

Validação nativa concluída: `Source/experiments/hand-anchor-0.3.0-original-pedal-discovery-20261016-234832/result.json` passou com a Silvia S15 manual. Os três contatos foram encontrados automaticamente; houve um aviso de busca e um fechamento. O reset manteve uma construção do personagem, contatos nativos corretos e nenhum novo aviso. Nenhuma calibração pessoal foi gravada. ZIP e settings anteriores foram restaurados pelo runner.
