# Trocas de marcha — 0.4.0 beta

Primeira integração das animações do Assetto Corsa ao rig compartilhado. Os
personagens usam os mesmos clips, sem criar modelos temporários por troca.

## Comportamento

- Paddle direito para subir; esquerdo para reduzir. O movimento importado dos
  dedos preserva o punho e a direção do volante.
- Câmbio manual usa a animação de alavanca. Sua posição relativa ao motorista
  seleciona a mão; o movimento original direito é espelhado para o lado esquerdo.
- Props com sinal `sequentialLeverY` identificam uma alavanca sequencial.
- Sem alavanca física identificada, não há gesto de alavanca. Paddles
  continuam independentes dessa detecção. Quando existe uma malha de alavanca
  mas não há contato utilizável, mantém-se apenas o gesto importado.
- Trocas internas de marcha em D ou S não acionam gestos. Mudanças de posição
  do seletor (P/R/N/D/S/M), inclusive P → N, acionam a alavanca. Em modo M, mudanças confirmadas
  acionam paddles, ou a alavanca sequencial identificada no veículo.
- A troca começa quando a marcha engata. Passagem pelo neutro não dispara outro
  gesto. Spawn/reset não contam como troca. Eventos repetidos durante um gesto
  são agrupados em uma próxima animação, sem fila ilimitada.
- Entrada e saída suaves retornam à posição atual das mãos no volante.
  Edição de mãos suspende os gestos.

O IK leva o centro da palma até a referência viva da alavanca, ajustando
cotovelo e antebraço sem mover o ombro. Prioriza o nó superior dos grupos
shifter/lever ou shifter/stick, os nós vinculados à malha da alavanca
(`_group_nodes`, preservados após a limpeza dos nomes dos grupos pelo jogo)
e depois props de manopla/alavanca. A consulta
dos candidatos ocorre apenas ao vincular o veículo; durante a animação só o
alvo escolhido é atualizado. O alvo é transformado para o espaço atual do
corpo, acompanhando a cabine. A aproximação e o retorno usam a mesma curva
suave do clip. Pivôs de props nem sempre coincidem com o centro da manopla;
o jogador pode calibrar o contato e a orientação em Hands → Gear lever.
O fechamento dos dedos continua derivado do clip.
A calibração existente de Body, Hands e Feet permanece independente.

## Calibração da alavanca

Em Hands → Setup, Editing target alterna entre Steering wheel e Gear lever. O editor
da alavanca oferece Move, Rotate, Fine adjustment, Reset, Cancel e Save, com
os mesmos controles de grade, profundidade e rotação dos demais editores.
A mão é selecionada pelo lado da alavanca e permanece segurando o contato
durante a edição, inclusive com a simulação pausada. Ao sair, retorna ao volante.

Save grava `hands.json.shifters[identidadeDaAlavanca][L ou R]`, preservando `wheels`
e todos os outros campos do arquivo. Não altera Body ou Feet. As posições e
rotações são relativas à cabine, independentes dos ajustes de Body. A mesma
malha de alavanca reutiliza a calibração em outro veículo com a mesma mão.
A mão oposta tem seu próprio ajuste e status. Perfis antigos sem lado são
mantidos na direita; ao salvar, o formato é atualizado preservando esse perfil.
Se só houver uma
referência de nó, a chave usa o veículo e o nome desse nó como alternativa.
Abrir, visualizar e cancelar não gravam configurações. Trocar de veículo ou
sair do editor invalida a sessão anterior.

Debug → Targets mostra em dourado o contato calibrado da alavanca, mesmo sem
troca em andamento; Values exibe sua identificação e coordenadas.

O painel mantém cabeçalho, abas e atalhos de seção fora da área de rolagem.
Os atalhos refletem os títulos visíveis, inclusive Position/Rotation e
Characters/Colors, e navegam dentro da aba sem encerrar a edição. Body separa os controles
de posição/rotação, Setup, Arm posture, Visibility e Animation; Head movement
fica em Animation. Character oferece atalhos para Characters e Colors.
Debug → Configurations inclui o status Gear lever: Saved, Not configured ou
Not found e usa o ícone SVG próprio de alavanca. O seletor de volante/alavanca
fica em Setup e só é habilitado durante a edição. Alternar o alvo reutiliza a
sessão do volante e mantém o ponto de rolagem. Voltar da alavanca descarta seu
preview não salvo; Save continua gravando somente o alvo em edição. Se não
houver alavanca, ainda é possível voltar ao volante durante
essa troca.

## Dados e implementação

`export_shift_animations.py` importa KSANIM v1 da instalação local:

- BMW 1M: `shift.ksanim` (alavanca).
- Ferrari 458: `shift_up.ksanim` e `shift_dw.ksanim` (paddles).

Os hashes e nomes dos ossos estão em `assets/ac_sdk/shift-provenance.json`.
O arquivo runtime `hotw/rigged/shifts.json` contém somente deltas de rotação,
sem malhas ou posições do carro de origem. O osso auxiliar Shoulder do arquivo
original não é aplicado: o ombro permanece ancorado no corpo.

`hotw_shiftEvents` observa marcha e transmissão no veículo, sem substituir
funções do controlador. Envia mensagens apenas em trocas relevantes. Uma
renovação a cada dois segundos mantém a observação ativa; após cinco segundos
sem renovação, ela deixa de enviar eventos. O observador não grava configurações.
`shiftAnimation` combina os clips com a pose antes do envio dos ossos nativos.

## Validação

`test_shift_animation.py` verifica movimentos dos dois paddles e alavanca nos
dois lados, isolamento dos membros, contato dos punhos, transições, valores
finitos, supressão de mudanças automáticas e expiração/reset do observador.
`game_shift_validation.lua`, incluído somente no ZIP temporário de teste,
verifica poses nativas, retorno ao volante e comunicação entre veículo e GE.

Revisão visual pelo autor: trocar marchas com o volante reto e virado, em carro
manual com volante à esquerda, manual à direita e carro com paddles. Conferir
os sete personagens. O teste numérico não substitui essa revisão do gesto.

Validação em 2026-10-21: teste nativo no Scintilla aprovado para paddle
direito/esquerdo, alavanca direita, retorno ao volante e comunicação
veículo → GE. Alavanca esquerda e seleção do lado passaram nos testes Lua;
ainda precisam da revisão visual no veículo. Regressões de runtime,
ancoragem das mãos e 240 poses com buffers reutilizados passaram.

IK/seletor validados em 2026-10-21: 60 alvos móveis nos dois braços em Lua;
no BeamNG, N → D → N → R no observador do Scintilla, contato com o nó 495
da alavanca do Bolide, término do gesto, retorno e reset do motorista.
Erro numérico de contato no teste nativo inferior a 1e-12 m; isso mede o
alvo detectado, não garante coincidência visual em todas as manoplas de mods.

## Pegada e visibilidade

A classificação distingue paddles, alavancas sequenciais e seletores DCT sem
paddles. O GT-IV oficial é a configuração `etkc/race_DCT.pc` (DCT), equipada
com paddles: mudanças em M usam paddles e P/R/N/D usam o seletor físico.
A transmissão sequencial comunica um evento próprio, e a referência de
`propAnimation/sequentialLever` também é reconhecida. Uma transmissão DCT sem
paddles usa sua alavanca física, quando presente.

As manoplas GRP A/B/B2 têm o centro medido offline em `shifterContacts.json`.
O contato usa esse centro, em vez do pivô na base da alavanca. A pose alinha os
dedos com o antebraço e mantém o lado do polegar voltado para cima. O cotovelo
segue um plano estável abaixo do ombro, acompanhando a trajetória da mão.
A manga distal acompanha a orientação da mão para manter a ligação no punho.

Body → Visibility oferece Upper body, Lower body e Official driver. Head
movement fica em Body → Animation. Upper/Lower body controlam tronco e pernas/sapatos do HOTW; Hands,
Arms e Head continuam independentes. Official driver restaura o personagem
nativo respeitando a opção de ocupantes do jogo e preservando os passageiros.
Head movement pode ser desligado sem ocultar a cabeça. As escolhas são salvas
em `settings/hotw/interface.json`. O antigo `visibility.body` é migrado para as
duas partes, preservando a escolha anterior. Os sete personagens têm partições
separadas com as mesmas faces, pesos, materiais, UVs e rig.

Ferramentas: `split_body_visibility.py` particiona as malhas preparadas e também
é chamado pelos exportadores; `export_shifter_contacts.py` mede manoplas dos
assets oficiais durante o desenvolvimento. Nenhuma das duas roda ao dirigir.

## Validação final da calibração

Em 2026-10-21, `hand-anchor-0.4.0-shifter-editor-driving-20261021-172022`
concluiu o teste nativo com sucesso: paddles no Scintilla, contato no Bolide,
alavanca sequencial no ETK, seletor do GT-IV e M1 → M2 por paddle no GT-IV
original em movimento. O DCT reduz automaticamente em baixa rotação; o teste
de subida precisa de condições em que o próprio jogo aceite a marcha.

O teste da interface abriu Hands → Gear lever, alterou posição e rotação,
confirmou o contato no preview, salvou em hands.json sem alterar wheels e
conferiu Cancel. Também verificou o motorista oficial visível, passageiro
preservado e Head movement desligado. Os testes Lua cobrem salvamento/releitura,
falha de gravação, sessões inválidas, ausência de alavanca e 20 transformações
de Body preservando posição/rotação da pegada na cabine.

Reorganização da interface validada no jogo em
`hand-anchor-0.4.0-interface-final-20261021-180223`: cabeçalho fixo, atalhos de
Body/Feet/Character/Debug, indicação da seção selecionada, seletor dentro de
Setup sem texto cortado, navegação sem perder a sessão, Save/Cancel e status
da alavanca no Debug. As capturas Body/Hands/Debug foram revisadas. O teste
restaura as configurações do usuário e retira suas capturas temporárias.

Revisão posterior validada em
`hand-anchor-0.4.0-editor-navigation-final-20261021-184528`: Editing target
desabilitado fora da edição, alternância volante/alavanca/volante sem recriar
a sessão do volante ou voltar ao topo, atalhos iguais aos títulos (incluindo
Rotation e Characters/Colors), Setup da alavanca sem linhas apenas informativas,
ícone próprio no Debug e Save/Cancel no formato separado por mão. Os testes
Lua confirmam L/R independentes na mesma malha, recarga dos dois ajustes e
migração do formato antigo sem aplicar o perfil direito na esquerda.

## Transmissões CVT — 23/10/2026

O observador reconhecia câmbios manual, sequencial, automático e DCT, mas
ignorava `cvtGearbox`. Assim, o Aurata podia ter target e calibração corretos
sem gerar um evento de animação. O tipo CVT agora participa da mesma resolução
única por veículo. A mudança de modo P/R/N/D/S gera o gesto de alavanca;
variações contínuas da relação não geram gestos. Os rótulos S1/S2/etc. mantêm
o mesmo modo S e também não geram novas idas à alavanca.

O levantamento dos JBeams oficiais encontrou esse tipo em Aurata (`utv`),
Sunburst (`sunburst2`), Wydra (`atv`) e no Sunburst simplificado de tráfego.
O Sunburst usa `shiftLogicName=cvtGearbox2`, mas seu dispositivo de transmissão
continua sendo `cvtGearbox`, portanto não requer uma exceção por modelo.
Inventário: `experiments/official-cvt-inventory-20261023.json`.

O teste `test_cvt_shift_events.py` reproduziu a ausência do primeiro gesto N→D
antes da correção. Ele verifica seleções, P/N com o mesmo índice numérico,
gesto único, supressão da variação CVT/Sport, reset, expiração e resolução sem
busca repetida durante a condução. Os testes anteriores de manual, sequencial,
automático, DCT e IK também passaram.

`hand-anchor-0.4.0-aurata-cvt-contact-20261023-001227` verificou o Aurata com
comandos reais do controlador: N→D→N→R→P→N, uma animação por seleção, contato
da palma e transform nativo da mão. Durante a condução, a relação passou de
3,5 a 1,5578 sem novos gestos. A seleção N→D também foi verificada antes do
teste de rodagem. As cinco poses pessoais novas/revisadas de alavanca foram
incluídas exatamente, preservando os demais padrões em `handsDefaults.json`.

`hand-anchor-0.4.0-official-cvt-modes-20261023-002442` confirmou as configurações
`base_CVT` e `base_EU_CVT` do Sunburst: D/S/N/R/P/N, uma animação de alavanca
por seleção, retorno ao volante, contato da palma e transform nativo da mão.
Os rótulos Sport são S1/S2/etc.; o teste compara o modo, assim como o observador.
As relações variaram de 3,58 a 1,6083/1,9965 durante a condução, sem gestos extras.
O relatório também contém observações de câmbio do Wydra, sem teste de pose;
esse veículo permanece fora do suporte HOTW conforme o escopo do usuário.
A fixture reutilizável `tests/fixtures/official_cvt_vehicles.json` mantém apenas
os dois casos suportados do Sunburst.
